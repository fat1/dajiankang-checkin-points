"""礼品兑换、核销与作废。"""

import secrets

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.audit import audit_admin, audit_member
from app.core.errors import BusinessError
from app.core.timeutil import now_cn
from app.models import (
    LEDGER_REDEEM,
    LEDGER_REFUND,
    ORDER_PENDING,
    ORDER_VERIFIED,
    ORDER_VOID,
    AdminUser,
    Gift,
    Member,
    PointLedger,
    RedeemOrder,
    Store,
    StoreMember,
)


def _balance(db: Session, member_id: int, store_id: int) -> int:
    """读取会员在门店的最新积分余额。"""
    return (
        db.scalar(
            select(StoreMember.points).where(StoreMember.member_id == member_id, StoreMember.store_id == store_id)
        )
        or 0
    )


def create_order(db: Session, member: Member, gift_id: int) -> RedeemOrder:
    """会员兑换一件礼品：扣库存、扣积分、生成待核销订单，全部在一个事务内。

    抛出:
        BusinessError: 礼品不可兑换、库存不足或积分不足
    """
    gift = db.get(Gift, gift_id)
    store = db.get(Store, gift.store_id) if gift else None
    if gift is None or not gift.on_shelf or store is None or store.deleted or not store.enabled:
        raise BusinessError("礼品已下架")

    # 带条件的原子更新：库存和积分任一不满足都不会被扣减
    stock_updated = db.execute(
        update(Gift).where(Gift.id == gift.id, Gift.on_shelf.is_(True), Gift.stock >= 1).values(stock=Gift.stock - 1)
    ).rowcount
    if not stock_updated:
        db.rollback()
        raise BusinessError("礼品库存不足")

    points_updated = db.execute(
        update(StoreMember)
        .where(
            StoreMember.member_id == member.id,
            StoreMember.store_id == gift.store_id,
            StoreMember.points >= gift.points_cost,
        )
        .values(points=StoreMember.points - gift.points_cost)
    ).rowcount
    if not points_updated:
        db.rollback()
        raise BusinessError("积分不足，无法兑换")

    now = now_cn()
    order = RedeemOrder(
        order_no=now.strftime("%Y%m%d%H%M%S") + f"{secrets.randbelow(10**6):06d}",
        member_id=member.id,
        store_id=gift.store_id,
        gift_id=gift.id,
        gift_name=gift.name,
        gift_image=gift.image_url,
        points_cost=gift.points_cost,
        verify_code=f"{secrets.randbelow(10**8):08d}",
        created_at=now,
    )
    db.add(order)
    db.flush()
    db.add(
        PointLedger(
            member_id=member.id,
            store_id=gift.store_id,
            type=LEDGER_REDEEM,
            delta=-gift.points_cost,
            balance_after=_balance(db, member.id, gift.store_id),
            ref_id=order.id,
            remark=f"兑换：{gift.name}",
            created_at=now,
        )
    )
    audit_member(
        db, member, "兑换礼品", store_id=gift.store_id, target=f"订单{order.order_no}", detail=f"{gift.name} -{gift.points_cost}积分"
    )
    db.commit()
    return order


def _take_pending(db: Session, order_id: int, store_id: int | None, new_status: str, admin: AdminUser) -> RedeemOrder:
    """把待核销订单原子地改为新状态，返回订单。

    参数:
        store_id: 数据范围；非 None 时订单必须属于该门店
    抛出:
        BusinessError: 订单不存在（或不在数据范围内）、订单已处理
    """
    order = db.get(RedeemOrder, order_id)
    if order is None or (store_id is not None and order.store_id != store_id):
        raise BusinessError("订单不存在")
    updated = db.execute(
        update(RedeemOrder)
        .where(RedeemOrder.id == order_id, RedeemOrder.status == ORDER_PENDING)
        .values(status=new_status, operator_id=admin.id, handled_at=now_cn())
    ).rowcount
    if not updated:
        db.rollback()
        raise BusinessError("订单已处理，请刷新后重试")
    db.refresh(order)
    return order


def verify_order(db: Session, order_id: int, store_id: int | None, admin: AdminUser) -> RedeemOrder:
    """核销订单（用户到店领取礼品）。"""
    order = _take_pending(db, order_id, store_id, ORDER_VERIFIED, admin)
    audit_admin(db, admin, "核销订单", store_id=order.store_id, target=f"订单{order.order_no}", detail=order.gift_name)
    db.commit()
    return order


def void_order(db: Session, order_id: int, store_id: int | None, admin: AdminUser) -> RedeemOrder:
    """作废订单：退回积分与库存，并写退回流水。"""
    order = _take_pending(db, order_id, store_id, ORDER_VOID, admin)
    db.execute(
        update(StoreMember)
        .where(StoreMember.member_id == order.member_id, StoreMember.store_id == order.store_id)
        .values(points=StoreMember.points + order.points_cost)
    )
    db.execute(update(Gift).where(Gift.id == order.gift_id).values(stock=Gift.stock + 1))
    db.add(
        PointLedger(
            member_id=order.member_id,
            store_id=order.store_id,
            type=LEDGER_REFUND,
            delta=order.points_cost,
            balance_after=_balance(db, order.member_id, order.store_id),
            ref_id=order.id,
            remark=f"订单作废退回：{order.gift_name}",
        )
    )
    audit_admin(
        db, admin, "作废订单", store_id=order.store_id, target=f"订单{order.order_no}", detail=f"退回{order.points_cost}积分"
    )
    db.commit()
    return order
