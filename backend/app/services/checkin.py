"""到店签到核心逻辑。"""

from dataclasses import dataclass
from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import audit_member
from app.core.geo import distance_m
from app.core.timeutil import now_cn, week_start
from app.models import (
    CHECKIN_FAILED,
    CHECKIN_SUCCESS,
    LEDGER_CHECKIN,
    CheckinRecord,
    Member,
    PointLedger,
    Store,
    StoreMember,
)
from app.services import rules


@dataclass
class CheckinResult:
    """签到结果，直接作为接口响应。"""

    success: bool
    code: str
    message: str
    distance_m: int
    points_awarded: int = 0
    checkin_count: int = 0
    balance: int = 0


def _success_count(db: Session, member_id: int, *, store_id: int | None, since, until=None) -> int:
    """统计会员在日期区间内的成功签到次数；store_id 为 None 时跨门店统计。"""
    stmt = select(func.count()).where(
        CheckinRecord.member_id == member_id,
        CheckinRecord.status == CHECKIN_SUCCESS,
        CheckinRecord.checkin_date >= since,
    )
    if until is not None:
        stmt = stmt.where(CheckinRecord.checkin_date <= until)
    if store_id is not None:
        stmt = stmt.where(CheckinRecord.store_id == store_id)
    return db.scalar(stmt) or 0


def _check_rules(db: Session, member: Member, store: Store, distance: float, accuracy: float | None, now: datetime):
    """依次校验签到条件。

    返回:
        (失败码, 失败提示, 生效规则, 当日本店已成功次数)；校验通过时失败码为 None
    """
    config = rules.get_config(db)
    rule = rules.resolve(config, store)
    today = now.date()

    if not store.enabled:
        return "STORE_CLOSED", "门店暂未开放", rule, 0
    if not store.checkin_enabled:
        return "CHECKIN_CLOSED", "本店签到活动已关闭", rule, 0
    if config.activity_start and now < config.activity_start:
        return "ACTIVITY_INACTIVE", "签到活动尚未开始", rule, 0
    if config.activity_end and now > config.activity_end:
        return "ACTIVITY_INACTIVE", "签到活动已结束", rule, 0
    if config.max_accuracy_m and accuracy is not None and accuracy > config.max_accuracy_m:
        return "LOW_ACCURACY", "定位信号较弱，请到开阔处重试", rule, 0
    if distance > rule.radius_m:
        return "OUT_OF_RANGE", "不在门店范围内，签到失败", rule, 0

    today_count = _success_count(db, member.id, store_id=store.id, since=today, until=today)
    if rule.daily_limit and today_count >= rule.daily_limit:
        return "DAILY_LIMIT", "今日已在本店签到", rule, today_count
    if config.member_daily_total_limit:
        total_today = _success_count(db, member.id, store_id=None, since=today, until=today)
        if total_today >= config.member_daily_total_limit:
            return "DAILY_TOTAL_LIMIT", "今日签到次数已达上限", rule, today_count
    if rule.weekly_limit:
        week_count = _success_count(db, member.id, store_id=store.id, since=week_start(today))
        if week_count >= rule.weekly_limit:
            return "WEEKLY_LIMIT", "本周签到次数已达上限", rule, today_count
    return None, "", rule, today_count


def perform_checkin(
    db: Session,
    member: Member,
    store_id: int,
    latitude: float,
    longitude: float,
    accuracy: float | None = None,
    now: datetime | None = None,
) -> CheckinResult:
    """执行一次签到；成功与失败都会写入签到记录。

    参数:
        member: 当前会员
        store_id: 目标门店
        latitude, longitude: 用户实时位置（GCJ-02）
        accuracy: 定位精度（米），可为空
        now: 当前时间，仅测试时传入
    抛出:
        HTTPException(404): 门店不存在
    """
    now = now or now_cn()
    store = db.get(Store, store_id)
    if store is None or store.deleted:
        raise HTTPException(404, "门店不存在")

    distance = distance_m(latitude, longitude, store.latitude, store.longitude)
    record = CheckinRecord(
        member_id=member.id,
        store_id=store.id,
        created_at=now,
        checkin_date=now.date(),
        latitude=latitude,
        longitude=longitude,
        accuracy=accuracy,
        distance_m=round(distance, 1),
    )

    code, message, rule, today_count = _check_rules(db, member, store, distance, accuracy, now)
    if code is None:
        record.status = CHECKIN_SUCCESS
        record.daily_seq = today_count + 1
        record.points = rule.points_per_checkin
        db.add(record)
        try:
            result = _grant_points(db, member, store, record, now)
            db.commit()
            return result
        except IntegrityError:
            # 并发重复提交撞上唯一约束：按当日已签到处理
            db.rollback()
            code, message = "DAILY_LIMIT", "今日已在本店签到"
            record = CheckinRecord(
                member_id=member.id,
                store_id=store.id,
                created_at=now,
                checkin_date=now.date(),
                latitude=latitude,
                longitude=longitude,
                accuracy=accuracy,
                distance_m=round(distance, 1),
            )

    record.status = CHECKIN_FAILED
    record.fail_reason = message
    db.add(record)
    db.commit()
    account = db.scalar(select(StoreMember).where(StoreMember.member_id == member.id, StoreMember.store_id == store.id))
    return CheckinResult(
        success=False,
        code=code,
        message=message,
        distance_m=round(distance),
        checkin_count=account.checkin_count if account else 0,
        balance=account.points if account else 0,
    )


def _grant_points(db: Session, member: Member, store: Store, record: CheckinRecord, now: datetime) -> CheckinResult:
    """写入成功签到记录并发放积分（不提交事务）。"""
    db.flush()  # 触发唯一约束校验
    account = db.scalar(select(StoreMember).where(StoreMember.member_id == member.id, StoreMember.store_id == store.id))
    if account is None:
        account = StoreMember(member_id=member.id, store_id=store.id, first_checkin_at=now)
        db.add(account)
        db.flush()
    # 用表达式做原子累加，避免并发下丢失更新
    db.execute(
        update(StoreMember)
        .where(StoreMember.id == account.id)
        .values(
            points=StoreMember.points + record.points,
            checkin_count=StoreMember.checkin_count + 1,
            last_checkin_at=now,
        )
    )
    db.refresh(account)
    db.add(
        PointLedger(
            member_id=member.id,
            store_id=store.id,
            type=LEDGER_CHECKIN,
            delta=record.points,
            balance_after=account.points,
            ref_id=record.id,
            remark="到店签到",
            created_at=now,
        )
    )
    audit_member(
        db,
        member,
        "签到成功",
        store_id=store.id,
        target=f"签到记录#{record.id}",
        detail=f"位置({record.latitude:.6f},{record.longitude:.6f}) 距门店{record.distance_m}米 +{record.points}积分",
    )
    return CheckinResult(
        success=True,
        code="OK",
        message="签到成功",
        distance_m=round(record.distance_m),
        points_awarded=record.points,
        checkin_count=account.checkin_count,
        balance=account.points,
    )
