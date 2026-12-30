"""门店运营接口：门店信息、会员、签到记录、积分流水、礼品、兑换订单。

所有接口的数据范围由 scope_store_id 决定：门店管理员恒为本店，总管理员可指定门店或查看全部。
"""

from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.audit import audit_admin
from app.core.deps import get_current_admin, paginate, require_store_id, scope_store_id
from app.core.timeutil import fmt
from app.db import get_db
from app.models import (
    LEDGER_CHECKIN,
    LEDGER_EXPIRE,
    LEDGER_REDEEM,
    LEDGER_REFUND,
    AdminUser,
    CheckinRecord,
    Gift,
    Member,
    PointLedger,
    RedeemOrder,
    Store,
    StoreMember,
)
from app.services import redeem, rules
from app.services.export import save_image, xlsx_response

router = APIRouter(prefix="/admin", tags=["后台-门店运营"])

EXPORT_LIMIT = 50_000
CHECKIN_STATUS_TEXT = {"success": "成功", "failed": "失败"}
LEDGER_TYPE_TEXT = {
    LEDGER_CHECKIN: "签到",
    LEDGER_REDEEM: "兑换",
    LEDGER_REFUND: "作废退回",
    LEDGER_EXPIRE: "过期",
}
ORDER_STATUS_TEXT = {"pending": "待核销", "verified": "已核销", "void": "已作废"}

Page = Query(1, ge=1)
PageSize = Query(20, ge=1, le=200)


def _keyword_filter(stmt, keyword: str | None):
    """按会员昵称或手机号模糊搜索。"""
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(or_(Member.nickname.like(like), Member.phone.like(like)))
    return stmt


def _date_filter(stmt, column, start_date: date | None, end_date: date | None):
    """按日期区间（含首尾）过滤 datetime 列。"""
    if start_date:
        stmt = stmt.where(column >= datetime.combine(start_date, datetime.min.time()))
    if end_date:
        stmt = stmt.where(column < datetime.combine(end_date + timedelta(days=1), datetime.min.time()))
    return stmt


def _scope_filter(stmt, column, scope: int | None):
    return stmt.where(column == scope) if scope is not None else stmt


# ---------------------------------------------------------------- 门店信息


def store_out(db: Session, store: Store) -> dict:
    """门店信息及当前生效规则。"""
    config = rules.get_config(db)
    rule = rules.resolve(config, store)
    return {
        "id": store.id,
        "name": store.name,
        "address": store.address,
        "phone": store.phone,
        "latitude": store.latitude,
        "longitude": store.longitude,
        "radius_m": store.radius_m,
        "points_per_checkin": store.points_per_checkin,
        "daily_limit": store.daily_limit,
        "weekly_limit": store.weekly_limit,
        "checkin_enabled": store.checkin_enabled,
        "enabled": store.enabled,
        "created_at": fmt(store.created_at),
        "rule_mode": config.rule_mode,
        "effective_rule": {
            "radius_m": rule.radius_m,
            "points_per_checkin": rule.points_per_checkin,
            "daily_limit": rule.daily_limit,
            "weekly_limit": rule.weekly_limit,
        },
    }


def _get_store(db: Session, store_id: int) -> Store:
    store = db.get(Store, store_id)
    if store is None or store.deleted:
        raise HTTPException(404, "门店不存在")
    return store


@router.get("/store")
def get_store(store_id: int = Depends(require_store_id), db: Session = Depends(get_db)) -> dict:
    """当前门店信息。"""
    result = store_out(db, _get_store(db, store_id))
    db.commit()
    return result


class StoreIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    address: str = Field("", max_length=255)
    phone: str = Field("", max_length=30)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    radius_m: int = Field(100, ge=10, le=5000)
    points_per_checkin: int = Field(10, ge=0, le=100000)
    daily_limit: int = Field(1, ge=0, le=100)
    weekly_limit: int = Field(0, ge=0, le=700)
    checkin_enabled: bool = True


@router.put("/store")
def update_store(
    body: StoreIn,
    store_id: int = Depends(require_store_id),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    """编辑门店信息、签到规则与签到开关。"""
    store = _get_store(db, store_id)
    for field, value in body.model_dump().items():
        setattr(store, field, value)
    audit_admin(db, admin, "编辑门店信息", store_id=store.id, target=store.name, detail=body.model_dump_json())
    db.commit()
    return store_out(db, store)


@router.post("/upload")
def upload(file: UploadFile, admin: AdminUser = Depends(get_current_admin)) -> dict:
    """上传礼品图片。"""
    return {"url": save_image(file)}


# ---------------------------------------------------------------- 会员


def _members_stmt(scope: int | None, keyword: str | None):
    stmt = (
        select(StoreMember, Member, Store.name)
        .join(Member, Member.id == StoreMember.member_id)
        .join(Store, Store.id == StoreMember.store_id)
        .order_by(StoreMember.last_checkin_at.desc())
    )
    return _keyword_filter(_scope_filter(stmt, StoreMember.store_id, scope), keyword)


def _member_row(account: StoreMember, member: Member, store_name: str) -> dict:
    return {
        "member_id": member.id,
        "nickname": member.nickname,
        "avatar_url": member.avatar_url,
        "phone": member.phone,
        "store_id": account.store_id,
        "store_name": store_name,
        "points": account.points,
        "checkin_count": account.checkin_count,
        "first_checkin_at": fmt(account.first_checkin_at),
        "last_checkin_at": fmt(account.last_checkin_at),
    }


@router.get("/members")
def list_members(
    keyword: str | None = None,
    page: int = Page,
    page_size: int = PageSize,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
) -> dict:
    """会员列表（每行是会员在某门店的账户）。"""
    rows, total = paginate(db, _members_stmt(scope, keyword), page, page_size)
    return {"total": total, "items": [_member_row(*row) for row in rows]}


@router.get("/members/export")
def export_members(
    keyword: str | None = None, scope: int | None = Depends(scope_store_id), db: Session = Depends(get_db)
):
    """导出会员表格。"""
    rows = db.execute(_members_stmt(scope, keyword).limit(EXPORT_LIMIT)).all()
    return xlsx_response(
        "会员列表",
        ["门店", "会员ID", "昵称", "手机号", "累计签到次数", "剩余积分", "首次签到时间", "最近签到时间"],
        (
            [
                store_name,
                member.id,
                member.nickname,
                member.phone,
                account.checkin_count,
                account.points,
                fmt(account.first_checkin_at),
                fmt(account.last_checkin_at),
            ]
            for account, member, store_name in rows
        ),
    )


@router.get("/members/{member_id}")
def member_detail(member_id: int, scope: int | None = Depends(scope_store_id), db: Session = Depends(get_db)) -> dict:
    """会员档案：账户概况及最近 100 条签到、积分、兑换记录（限定在数据范围内）。"""
    accounts = db.execute(_members_stmt(scope, None).where(StoreMember.member_id == member_id)).all()
    if not accounts:
        raise HTTPException(404, "会员不存在")
    member = accounts[0][1]

    checkins = db.execute(
        _scope_filter(_checkins_stmt().where(CheckinRecord.member_id == member_id), CheckinRecord.store_id, scope).limit(100)
    ).all()
    ledger = db.execute(
        _scope_filter(_ledger_stmt().where(PointLedger.member_id == member_id), PointLedger.store_id, scope).limit(100)
    ).all()
    orders = db.execute(
        _scope_filter(_orders_stmt().where(RedeemOrder.member_id == member_id), RedeemOrder.store_id, scope).limit(100)
    ).all()
    return {
        "member": {
            "id": member.id,
            "nickname": member.nickname,
            "avatar_url": member.avatar_url,
            "phone": member.phone,
            "created_at": fmt(member.created_at),
        },
        "accounts": [_member_row(*row) for row in accounts],
        "checkins": [_checkin_row(*row) for row in checkins],
        "ledger": [_ledger_row(*row) for row in ledger],
        "orders": [_order_row(*row) for row in orders],
    }


# ---------------------------------------------------------------- 签到记录


def _checkins_stmt():
    return (
        select(CheckinRecord, Member, Store.name)
        .join(Member, Member.id == CheckinRecord.member_id)
        .join(Store, Store.id == CheckinRecord.store_id)
        .order_by(CheckinRecord.id.desc())
    )


def _checkins_filtered(scope, keyword, status, start_date, end_date):
    stmt = _keyword_filter(_scope_filter(_checkins_stmt(), CheckinRecord.store_id, scope), keyword)
    if status:
        stmt = stmt.where(CheckinRecord.status == status)
    if start_date:
        stmt = stmt.where(CheckinRecord.checkin_date >= start_date)
    if end_date:
        stmt = stmt.where(CheckinRecord.checkin_date <= end_date)
    return stmt


def _checkin_row(record: CheckinRecord, member: Member, store_name: str) -> dict:
    return {
        "id": record.id,
        "member_id": member.id,
        "nickname": member.nickname,
        "phone": member.phone,
        "store_id": record.store_id,
        "store_name": store_name,
        "created_at": fmt(record.created_at),
        "latitude": record.latitude,
        "longitude": record.longitude,
        "accuracy": record.accuracy,
        "distance_m": record.distance_m,
        "points": record.points,
        "status": record.status,
        "fail_reason": record.fail_reason,
    }


@router.get("/checkins")
def list_checkins(
    keyword: str | None = None,
    status: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = Page,
    page_size: int = PageSize,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
) -> dict:
    """签到记录（含失败记录）。"""
    rows, total = paginate(db, _checkins_filtered(scope, keyword, status, start_date, end_date), page, page_size)
    return {"total": total, "items": [_checkin_row(*row) for row in rows]}


@router.get("/checkins/export")
def export_checkins(
    keyword: str | None = None,
    status: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
):
    """导出签到记录。"""
    rows = db.execute(_checkins_filtered(scope, keyword, status, start_date, end_date).limit(EXPORT_LIMIT)).all()
    return xlsx_response(
        "签到记录",
        ["门店", "会员ID", "昵称", "手机号", "签到时间", "纬度", "经度", "距门店(米)", "获赠积分", "状态", "失败原因"],
        (
            [
                store_name,
                member.id,
                member.nickname,
                member.phone,
                fmt(record.created_at),
                record.latitude,
                record.longitude,
                record.distance_m,
                record.points,
                CHECKIN_STATUS_TEXT.get(record.status, record.status),
                record.fail_reason,
            ]
            for record, member, store_name in rows
        ),
    )


# ---------------------------------------------------------------- 积分流水


def _ledger_stmt():
    return (
        select(PointLedger, Member, Store.name)
        .join(Member, Member.id == PointLedger.member_id)
        .join(Store, Store.id == PointLedger.store_id)
        .order_by(PointLedger.id.desc())
    )


def _ledger_filtered(scope, keyword, type_, start_date, end_date):
    stmt = _keyword_filter(_scope_filter(_ledger_stmt(), PointLedger.store_id, scope), keyword)
    if type_:
        stmt = stmt.where(PointLedger.type == type_)
    return _date_filter(stmt, PointLedger.created_at, start_date, end_date)


def _ledger_row(entry: PointLedger, member: Member, store_name: str) -> dict:
    return {
        "id": entry.id,
        "member_id": member.id,
        "nickname": member.nickname,
        "phone": member.phone,
        "store_id": entry.store_id,
        "store_name": store_name,
        "type": entry.type,
        "delta": entry.delta,
        "balance_after": entry.balance_after,
        "remark": entry.remark,
        "created_at": fmt(entry.created_at),
    }


@router.get("/points")
def list_points(
    keyword: str | None = None,
    type: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = Page,
    page_size: int = PageSize,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
) -> dict:
    """积分流水，并返回当前筛选条件下的发放与扣减合计。"""
    stmt = _ledger_filtered(scope, keyword, type, start_date, end_date)
    rows, total = paginate(db, stmt, page, page_size)
    filtered = stmt.order_by(None).subquery()
    issued = db.scalar(select(func.coalesce(func.sum(filtered.c.delta), 0)).where(filtered.c.delta > 0)) or 0
    deducted = db.scalar(select(func.coalesce(func.sum(filtered.c.delta), 0)).where(filtered.c.delta < 0)) or 0
    return {
        "total": total,
        "items": [_ledger_row(*row) for row in rows],
        "summary": {"increase": issued, "decrease": -deducted},
    }


@router.get("/points/export")
def export_points(
    keyword: str | None = None,
    type: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
):
    """导出积分流水。"""
    rows = db.execute(_ledger_filtered(scope, keyword, type, start_date, end_date).limit(EXPORT_LIMIT)).all()
    return xlsx_response(
        "积分流水",
        ["门店", "会员ID", "昵称", "手机号", "时间", "类型", "变动积分", "变动后余额", "备注"],
        (
            [
                store_name,
                member.id,
                member.nickname,
                member.phone,
                fmt(entry.created_at),
                LEDGER_TYPE_TEXT.get(entry.type, entry.type),
                entry.delta,
                entry.balance_after,
                entry.remark,
            ]
            for entry, member, store_name in rows
        ),
    )


# ---------------------------------------------------------------- 礼品


def _gift_out(gift: Gift, store_name: str) -> dict:
    return {
        "id": gift.id,
        "store_id": gift.store_id,
        "store_name": store_name,
        "name": gift.name,
        "image_url": gift.image_url,
        "description": gift.description,
        "points_cost": gift.points_cost,
        "stock": gift.stock,
        "on_shelf": gift.on_shelf,
        "created_at": fmt(gift.created_at),
    }


class GiftIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    image_url: str = Field("", max_length=255)
    description: str = Field("", max_length=2000)
    points_cost: int = Field(ge=1, le=10_000_000)
    stock: int = Field(ge=0, le=10_000_000)
    on_shelf: bool = True


@router.get("/gifts")
def list_gifts(
    keyword: str | None = None,
    on_shelf: bool | None = None,
    page: int = Page,
    page_size: int = PageSize,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
) -> dict:
    """礼品列表。"""
    stmt = select(Gift, Store.name).join(Store, Store.id == Gift.store_id).order_by(Gift.id.desc())
    stmt = _scope_filter(stmt, Gift.store_id, scope)
    if keyword:
        stmt = stmt.where(Gift.name.like(f"%{keyword.strip()}%"))
    if on_shelf is not None:
        stmt = stmt.where(Gift.on_shelf.is_(on_shelf))
    rows, total = paginate(db, stmt, page, page_size)
    return {"total": total, "items": [_gift_out(*row) for row in rows]}


@router.post("/gifts")
def create_gift(
    body: GiftIn,
    store_id: int = Depends(require_store_id),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    """新增礼品。"""
    store = _get_store(db, store_id)
    gift = Gift(store_id=store_id, **body.model_dump())
    db.add(gift)
    db.flush()
    audit_admin(db, admin, "新增礼品", store_id=store_id, target=gift.name, detail=body.model_dump_json())
    db.commit()
    return _gift_out(gift, store.name)


@router.put("/gifts/{gift_id}")
def update_gift(
    gift_id: int,
    body: GiftIn,
    scope: int | None = Depends(scope_store_id),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    """编辑礼品（含上下架、库存）。"""
    gift = db.get(Gift, gift_id)
    if gift is None or (scope is not None and gift.store_id != scope):
        raise HTTPException(404, "礼品不存在")
    for field, value in body.model_dump().items():
        setattr(gift, field, value)
    audit_admin(db, admin, "编辑礼品", store_id=gift.store_id, target=gift.name, detail=body.model_dump_json())
    db.commit()
    return _gift_out(gift, _get_store(db, gift.store_id).name)


# ---------------------------------------------------------------- 兑换订单


def _orders_stmt():
    return (
        select(RedeemOrder, Member, Store.name)
        .join(Member, Member.id == RedeemOrder.member_id)
        .join(Store, Store.id == RedeemOrder.store_id)
        .order_by(RedeemOrder.id.desc())
    )


def _orders_filtered(scope, keyword, status, start_date, end_date):
    stmt = _scope_filter(_orders_stmt(), RedeemOrder.store_id, scope)
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(
            or_(
                Member.nickname.like(like),
                Member.phone.like(like),
                RedeemOrder.verify_code == keyword.strip(),
                RedeemOrder.order_no == keyword.strip(),
                RedeemOrder.gift_name.like(like),
            )
        )
    if status:
        stmt = stmt.where(RedeemOrder.status == status)
    return _date_filter(stmt, RedeemOrder.created_at, start_date, end_date)


def _order_row(order: RedeemOrder, member: Member, store_name: str) -> dict:
    return {
        "id": order.id,
        "order_no": order.order_no,
        "member_id": member.id,
        "nickname": member.nickname,
        "phone": member.phone,
        "store_id": order.store_id,
        "store_name": store_name,
        "gift_name": order.gift_name,
        "gift_image": order.gift_image,
        "points_cost": order.points_cost,
        "status": order.status,
        "verify_code": order.verify_code,
        "created_at": fmt(order.created_at),
        "handled_at": fmt(order.handled_at),
    }


@router.get("/orders")
def list_orders(
    keyword: str | None = None,
    status: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    page: int = Page,
    page_size: int = PageSize,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
) -> dict:
    """兑换订单；keyword 可为昵称、手机号、礼品名、核销码或订单号。"""
    rows, total = paginate(db, _orders_filtered(scope, keyword, status, start_date, end_date), page, page_size)
    return {"total": total, "items": [_order_row(*row) for row in rows]}


@router.get("/orders/export")
def export_orders(
    keyword: str | None = None,
    status: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
):
    """导出兑换订单。"""
    rows = db.execute(_orders_filtered(scope, keyword, status, start_date, end_date).limit(EXPORT_LIMIT)).all()
    return xlsx_response(
        "兑换订单",
        ["门店", "订单号", "会员ID", "昵称", "手机号", "礼品", "消耗积分", "状态", "核销码", "兑换时间", "处理时间"],
        (
            [
                store_name,
                order.order_no,
                member.id,
                member.nickname,
                member.phone,
                order.gift_name,
                order.points_cost,
                ORDER_STATUS_TEXT.get(order.status, order.status),
                order.verify_code,
                fmt(order.created_at),
                fmt(order.handled_at),
            ]
            for order, member, store_name in rows
        ),
    )


@router.post("/orders/{order_id}/verify")
def verify_order(
    order_id: int,
    scope: int | None = Depends(scope_store_id),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    """核销订单。"""
    order = redeem.verify_order(db, order_id, scope, admin)
    return {"id": order.id, "status": order.status, "handled_at": fmt(order.handled_at)}


@router.post("/orders/{order_id}/void")
def void_order(
    order_id: int,
    scope: int | None = Depends(scope_store_id),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    """作废订单并退回积分、库存。"""
    order = redeem.void_order(db, order_id, scope, admin)
    return {"id": order.id, "status": order.status, "handled_at": fmt(order.handled_at)}
