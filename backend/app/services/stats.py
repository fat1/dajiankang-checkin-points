"""数据统计：总览、趋势、门店对比、周期报表。store_id 为 None 表示全部门店。"""

from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.timeutil import now_cn
from app.models import (
    CHECKIN_SUCCESS,
    LEDGER_CHECKIN,
    LEDGER_REDEEM,
    LEDGER_REFUND,
    ORDER_PENDING,
    ORDER_VOID,
    CheckinRecord,
    PointLedger,
    RedeemOrder,
    Store,
)


def _scoped(stmt, column, store_id: int | None):
    """按门店范围给查询加过滤条件。"""
    return stmt.where(column == store_id) if store_id is not None else stmt


def _success_checkins(store_id: int | None):
    """成功签到记录的基础过滤条件。"""
    conditions = [CheckinRecord.status == CHECKIN_SUCCESS]
    if store_id is not None:
        conditions.append(CheckinRecord.store_id == store_id)
    return conditions


def overview(db: Session, store_id: int | None) -> dict:
    """核心指标：签到人数/次数、积分发放与消耗、兑换数量。"""
    today = now_cn().date()
    base = _success_checkins(store_id)
    distinct_members = func.count(func.distinct(CheckinRecord.member_id))

    def ledger_sum(types: tuple[str, ...]) -> int:
        stmt = select(func.coalesce(func.sum(PointLedger.delta), 0)).where(PointLedger.type.in_(types))
        return db.scalar(_scoped(stmt, PointLedger.store_id, store_id)) or 0

    def order_count(*conditions) -> int:
        stmt = select(func.count()).select_from(RedeemOrder).where(*conditions)
        return db.scalar(_scoped(stmt, RedeemOrder.store_id, store_id)) or 0

    return {
        "today_checkin_members": db.scalar(select(distinct_members).where(*base, CheckinRecord.checkin_date == today)),
        "month_checkin_members": db.scalar(
            select(distinct_members).where(*base, CheckinRecord.checkin_date >= today.replace(day=1))
        ),
        "total_checkin_members": db.scalar(select(distinct_members).where(*base)),
        "total_checkins": db.scalar(select(func.count()).select_from(CheckinRecord).where(*base)),
        "points_issued": ledger_sum((LEDGER_CHECKIN,)),
        # 兑换扣减为负数，作废退回为正数，两者相加取反即净消耗
        "points_consumed": -ledger_sum((LEDGER_REDEEM, LEDGER_REFUND)),
        "gifts_redeemed": order_count(RedeemOrder.status != ORDER_VOID),
        "pending_orders": order_count(RedeemOrder.status == ORDER_PENDING),
    }


def _to_date(value) -> date:
    """func.date 在 SQLite 返回字符串、在 MySQL 返回 date，这里统一成 date。"""
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _daily_rows(db: Session, store_id: int | None, start: date, end: date) -> dict[date, dict]:
    """按天汇总签到次数、签到会员集合、发放积分、兑换数量与消耗积分。"""
    days: dict[date, dict] = defaultdict(
        lambda: {"checkins": 0, "members": set(), "points_issued": 0, "redeemed": 0, "points_consumed": 0}
    )
    checkin_stmt = (
        select(CheckinRecord.checkin_date, CheckinRecord.member_id, func.count(), func.sum(CheckinRecord.points))
        .where(*_success_checkins(store_id), CheckinRecord.checkin_date.between(start, end))
        .group_by(CheckinRecord.checkin_date, CheckinRecord.member_id)
    )
    for day, member_id, count, points in db.execute(checkin_stmt):
        bucket = days[day]
        bucket["checkins"] += count
        bucket["members"].add(member_id)
        bucket["points_issued"] += points or 0

    order_day = func.date(RedeemOrder.created_at)
    order_stmt = (
        select(order_day, func.count(), func.sum(RedeemOrder.points_cost))
        .where(
            RedeemOrder.status != ORDER_VOID,
            RedeemOrder.created_at >= datetime.combine(start, datetime.min.time()),
            RedeemOrder.created_at < datetime.combine(end + timedelta(days=1), datetime.min.time()),
        )
        .group_by(order_day)
    )
    for day, count, points in db.execute(_scoped(order_stmt, RedeemOrder.store_id, store_id)):
        bucket = days[_to_date(day)]
        bucket["redeemed"] += count
        bucket["points_consumed"] += points or 0
    return days


def trend(db: Session, store_id: int | None, days: int) -> list[dict]:
    """最近 days 天的每日趋势（无数据的日期补 0）。"""
    end = now_cn().date()
    start = end - timedelta(days=days - 1)
    rows = _daily_rows(db, store_id, start, end)
    result = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        bucket = rows.get(day)
        result.append(
            {
                "date": day.isoformat(),
                "checkins": bucket["checkins"] if bucket else 0,
                "members": len(bucket["members"]) if bucket else 0,
                "points_issued": bucket["points_issued"] if bucket else 0,
                "redeemed": bucket["redeemed"] if bucket else 0,
            }
        )
    return result


def _period_key(day: date, period: str) -> str:
    """把日期映射到报表周期标签。"""
    match period:
        case "week":
            iso = day.isocalendar()
            return f"{iso.year}-W{iso.week:02d}"
        case "month":
            return day.strftime("%Y-%m")
        case "year":
            return str(day.year)
        case _:
            return day.isoformat()


def report(db: Session, store_id: int | None, period: str, start: date, end: date) -> list[dict]:
    """按日/周/月/年生成报表，周期按时间倒序。"""
    buckets: dict[str, dict] = {}
    for day, row in _daily_rows(db, store_id, start, end).items():
        bucket = buckets.setdefault(
            _period_key(day, period),
            {"checkins": 0, "members": set(), "points_issued": 0, "redeemed": 0, "points_consumed": 0},
        )
        bucket["members"] |= row["members"]
        for field in ("checkins", "points_issued", "redeemed", "points_consumed"):
            bucket[field] += row[field]
    return [
        {
            "period": key,
            "checkins": bucket["checkins"],
            "members": len(bucket["members"]),
            "points_issued": bucket["points_issued"],
            "redeemed": bucket["redeemed"],
            "points_consumed": bucket["points_consumed"],
        }
        for key, bucket in sorted(buckets.items(), reverse=True)
    ]


def hot_gifts(db: Session, store_id: int | None, limit: int = 10) -> list[dict]:
    """热门兑换礼品排行。"""
    stmt = (
        select(RedeemOrder.gift_name, func.count().label("count"), func.sum(RedeemOrder.points_cost))
        .where(RedeemOrder.status != ORDER_VOID)
        # 按礼品名聚合：查看全部门店时，各店同名礼品合并为一行
        .group_by(RedeemOrder.gift_name)
        .order_by(func.count().desc())
        .limit(limit)
    )
    return [
        {"gift_name": name, "count": count, "points": points or 0}
        for name, count, points in db.execute(_scoped(stmt, RedeemOrder.store_id, store_id))
    ]


def store_compare(db: Session) -> list[dict]:
    """各门店的签到、积分、兑换数据对比（总管理员用）。"""
    stores = db.execute(select(Store.id, Store.name).where(Store.deleted.is_(False)).order_by(Store.id)).all()
    return [{"store_id": store_id, "store_name": name, **overview(db, store_id)} for store_id, name in stores]
