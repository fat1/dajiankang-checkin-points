"""小程序端接口。"""

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import get_current_member, paginate
from app.core.geo import distance_m
from app.core.security import create_token
from app.core.timeutil import fmt, now_cn
from app.db import get_db
from app.models import CHECKIN_SUCCESS, CheckinRecord, Gift, Member, PointLedger, RedeemOrder, Store, StoreMember
from app.services import checkin, redeem, rules, wechat
from app.services.export import save_image

router = APIRouter(prefix="/mp", tags=["小程序"])


def _member_out(member: Member) -> dict:
    return {"id": member.id, "nickname": member.nickname, "avatar_url": member.avatar_url, "phone": member.phone}


def _order_out(order: RedeemOrder, store_name: str) -> dict:
    return {
        "id": order.id,
        "order_no": order.order_no,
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


class LoginIn(BaseModel):
    code: str = Field(min_length=1)


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)) -> dict:
    """微信静默登录：首次登录自动注册会员。"""
    openid = wechat.code2session(body.code)
    member = db.scalar(select(Member).where(Member.openid == openid))
    if member is None:
        member = Member(openid=openid)
        db.add(member)
        db.commit()
    return {"token": create_token(member.id, "member"), "member": _member_out(member)}


@router.get("/config")
def public_config(db: Session = Depends(get_db)) -> dict:
    """小程序需要的公开配置。"""
    config = rules.get_config(db)
    db.commit()
    return {"phone_auth_enabled": config.phone_auth_enabled}


class ProfileIn(BaseModel):
    nickname: str | None = Field(None, max_length=64)
    avatar_url: str | None = Field(None, max_length=255)


@router.put("/me")
def update_profile(body: ProfileIn, member: Member = Depends(get_current_member), db: Session = Depends(get_db)) -> dict:
    """更新昵称、头像。"""
    if body.nickname is not None:
        member.nickname = body.nickname.strip()
    if body.avatar_url is not None:
        member.avatar_url = body.avatar_url
    db.commit()
    return _member_out(member)


class PhoneIn(BaseModel):
    code: str


@router.post("/me/phone")
def bind_phone(body: PhoneIn, member: Member = Depends(get_current_member), db: Session = Depends(get_db)) -> dict:
    """用手机号快速验证组件的 code 绑定手机号。"""
    member.phone = wechat.get_phone_number(body.code)
    db.commit()
    return _member_out(member)


@router.post("/upload")
def upload(file: UploadFile, member: Member = Depends(get_current_member)) -> dict:
    """上传头像图片。"""
    return {"url": save_image(file)}


@router.get("/me/summary")
def my_summary(member: Member = Depends(get_current_member), db: Session = Depends(get_db)) -> dict:
    """个人中心：总签到次数、总积分、各门店积分账户。"""
    rows = db.execute(
        select(StoreMember, Store.name)
        .join(Store, Store.id == StoreMember.store_id)
        .where(StoreMember.member_id == member.id)
        .order_by(StoreMember.last_checkin_at.desc())
    ).all()
    accounts = [
        {
            "store_id": account.store_id,
            "store_name": name,
            "points": account.points,
            "checkin_count": account.checkin_count,
            "first_checkin_at": fmt(account.first_checkin_at),
            "last_checkin_at": fmt(account.last_checkin_at),
        }
        for account, name in rows
    ]
    return {
        "member": _member_out(member),
        "total_checkins": sum(item["checkin_count"] for item in accounts),
        "total_points": sum(item["points"] for item in accounts),
        "accounts": accounts,
    }


@router.get("/stores")
def list_stores(
    latitude: float | None = None,
    longitude: float | None = None,
    member: Member = Depends(get_current_member),
    db: Session = Depends(get_db),
) -> list[dict]:
    """门店列表；传入当前位置时附带距离并按由近到远排序。"""
    config = rules.get_config(db)
    stores = db.scalars(select(Store).where(Store.deleted.is_(False), Store.enabled.is_(True))).all()
    accounts = {
        account.store_id: account
        for account in db.scalars(select(StoreMember).where(StoreMember.member_id == member.id))
    }
    today = now_cn().date()
    today_counts = dict(
        db.execute(
            select(CheckinRecord.store_id, func.count())
            .where(
                CheckinRecord.member_id == member.id,
                CheckinRecord.status == CHECKIN_SUCCESS,
                CheckinRecord.checkin_date == today,
            )
            .group_by(CheckinRecord.store_id)
        ).all()
    )
    db.commit()
    result = []
    for store in stores:
        rule = rules.resolve(config, store)
        account = accounts.get(store.id)
        distance = (
            round(distance_m(latitude, longitude, store.latitude, store.longitude))
            if latitude is not None and longitude is not None
            else None
        )
        today_count = today_counts.get(store.id, 0)
        result.append(
            {
                "id": store.id,
                "name": store.name,
                "address": store.address,
                "phone": store.phone,
                "latitude": store.latitude,
                "longitude": store.longitude,
                "radius_m": rule.radius_m,
                "points_per_checkin": rule.points_per_checkin,
                "checkin_enabled": store.checkin_enabled,
                "distance_m": distance,
                "in_range": distance is not None and distance <= rule.radius_m,
                "checked_today": bool(rule.daily_limit) and today_count >= rule.daily_limit,
                "my_points": account.points if account else 0,
                "my_checkin_count": account.checkin_count if account else 0,
            }
        )
    result.sort(key=lambda item: item["distance_m"] if item["distance_m"] is not None else float("inf"))
    return result


class CheckinIn(BaseModel):
    store_id: int
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy: float | None = Field(None, ge=0)


@router.post("/checkin")
def do_checkin(
    body: CheckinIn, member: Member = Depends(get_current_member), db: Session = Depends(get_db)
) -> checkin.CheckinResult:
    """门店签到。失败也返回 200，由 success 与 message 表达结果。"""
    return checkin.perform_checkin(db, member, body.store_id, body.latitude, body.longitude, body.accuracy)


@router.get("/checkins")
def my_checkins(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    member: Member = Depends(get_current_member),
    db: Session = Depends(get_db),
) -> dict:
    """个人成功签到记录。"""
    stmt = (
        select(CheckinRecord, Store.name)
        .join(Store, Store.id == CheckinRecord.store_id)
        .where(CheckinRecord.member_id == member.id, CheckinRecord.status == CHECKIN_SUCCESS)
        .order_by(CheckinRecord.id.desc())
    )
    rows, total = paginate(db, stmt, page, page_size)
    return {
        "total": total,
        "items": [
            {"id": record.id, "store_name": name, "points": record.points, "created_at": fmt(record.created_at)}
            for record, name in rows
        ],
    }


@router.get("/points/ledger")
def my_ledger(
    store_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    member: Member = Depends(get_current_member),
    db: Session = Depends(get_db),
) -> dict:
    """个人积分明细。"""
    stmt = (
        select(PointLedger, Store.name)
        .join(Store, Store.id == PointLedger.store_id)
        .where(PointLedger.member_id == member.id)
        .order_by(PointLedger.id.desc())
    )
    if store_id is not None:
        stmt = stmt.where(PointLedger.store_id == store_id)
    rows, total = paginate(db, stmt, page, page_size)
    return {
        "total": total,
        "items": [
            {
                "id": entry.id,
                "store_name": name,
                "type": entry.type,
                "delta": entry.delta,
                "balance_after": entry.balance_after,
                "remark": entry.remark,
                "created_at": fmt(entry.created_at),
            }
            for entry, name in rows
        ],
    }


def _gift_out(gift: Gift) -> dict:
    return {
        "id": gift.id,
        "store_id": gift.store_id,
        "name": gift.name,
        "image_url": gift.image_url,
        "description": gift.description,
        "points_cost": gift.points_cost,
        "stock": gift.stock,
    }


@router.get("/gifts")
def list_gifts(store_id: int, member: Member = Depends(get_current_member), db: Session = Depends(get_db)) -> dict:
    """某门店在架礼品，并返回会员在该店的积分余额。"""
    gifts = db.scalars(
        select(Gift).where(Gift.store_id == store_id, Gift.on_shelf.is_(True)).order_by(Gift.points_cost, Gift.id)
    ).all()
    points = db.scalar(
        select(StoreMember.points).where(StoreMember.member_id == member.id, StoreMember.store_id == store_id)
    )
    return {"my_points": points or 0, "items": [_gift_out(gift) for gift in gifts]}


@router.get("/gifts/{gift_id}")
def gift_detail(gift_id: int, member: Member = Depends(get_current_member), db: Session = Depends(get_db)) -> dict:
    """礼品详情。"""
    gift = db.get(Gift, gift_id)
    if gift is None or not gift.on_shelf:
        raise HTTPException(404, "礼品已下架")
    store = db.get(Store, gift.store_id)
    points = db.scalar(
        select(StoreMember.points).where(StoreMember.member_id == member.id, StoreMember.store_id == gift.store_id)
    )
    return {**_gift_out(gift), "store_name": store.name, "store_address": store.address, "my_points": points or 0}


class OrderIn(BaseModel):
    gift_id: int


@router.post("/orders")
def create_order(body: OrderIn, member: Member = Depends(get_current_member), db: Session = Depends(get_db)) -> dict:
    """兑换礼品。"""
    order = redeem.create_order(db, member, body.gift_id)
    store = db.get(Store, order.store_id)
    return _order_out(order, store.name)


@router.get("/orders")
def my_orders(
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    member: Member = Depends(get_current_member),
    db: Session = Depends(get_db),
) -> dict:
    """个人兑换订单。"""
    stmt = (
        select(RedeemOrder, Store.name)
        .join(Store, Store.id == RedeemOrder.store_id)
        .where(RedeemOrder.member_id == member.id)
        .order_by(RedeemOrder.id.desc())
    )
    if status:
        stmt = stmt.where(RedeemOrder.status == status)
    rows, total = paginate(db, stmt, page, page_size)
    return {"total": total, "items": [_order_out(order, name) for order, name in rows]}
