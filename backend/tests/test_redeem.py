"""兑换、核销、作废测试。"""

import pytest
from sqlalchemy import select

from app.core.errors import BusinessError
from app.models import PointLedger, StoreMember
from app.services import redeem


def _give_points(db, member, store, points):
    db.add(StoreMember(member_id=member.id, store_id=store.id, points=points))
    db.commit()


def _points(db, member, store):
    return db.scalar(
        select(StoreMember.points).where(StoreMember.member_id == member.id, StoreMember.store_id == store.id)
    )


def test_redeem_deducts_points_and_stock(db, world):
    _give_points(db, world["alice"], world["store_a"], 50)
    order = redeem.create_order(db, world["alice"], world["gift"].id)
    db.refresh(world["gift"])
    assert order.status == "pending" and len(order.verify_code) == 8
    assert _points(db, world["alice"], world["store_a"]) == 30
    assert world["gift"].stock == 0
    entry = db.scalars(select(PointLedger)).one()
    assert (entry.type, entry.delta, entry.balance_after) == ("redeem", -20, 30)


def test_redeem_insufficient_points_keeps_stock(db, world):
    _give_points(db, world["alice"], world["store_a"], 19)
    with pytest.raises(BusinessError, match="积分不足"):
        redeem.create_order(db, world["alice"], world["gift"].id)
    db.refresh(world["gift"])
    assert world["gift"].stock == 1
    assert _points(db, world["alice"], world["store_a"]) == 19


def test_redeem_points_from_other_store_cannot_be_used(db, world):
    _give_points(db, world["alice"], world["store_b"], 500)
    with pytest.raises(BusinessError, match="积分不足"):
        redeem.create_order(db, world["alice"], world["gift"].id)


def test_redeem_out_of_stock_does_not_oversell(db, world):
    _give_points(db, world["alice"], world["store_a"], 50)
    _give_points(db, world["bob"], world["store_a"], 50)
    redeem.create_order(db, world["alice"], world["gift"].id)
    with pytest.raises(BusinessError, match="库存不足"):
        redeem.create_order(db, world["bob"], world["gift"].id)
    assert _points(db, world["bob"], world["store_a"]) == 50


def test_verify_then_cannot_void(db, world):
    _give_points(db, world["alice"], world["store_a"], 50)
    order = redeem.create_order(db, world["alice"], world["gift"].id)
    verified = redeem.verify_order(db, order.id, world["store_a"].id, world["admin_a"])
    assert verified.status == "verified" and verified.operator_id == world["admin_a"].id
    with pytest.raises(BusinessError, match="已处理"):
        redeem.void_order(db, order.id, world["store_a"].id, world["admin_a"])


def test_void_refunds_points_and_stock(db, world):
    _give_points(db, world["alice"], world["store_a"], 50)
    order = redeem.create_order(db, world["alice"], world["gift"].id)
    redeem.void_order(db, order.id, world["store_a"].id, world["admin_a"])
    db.refresh(world["gift"])
    assert _points(db, world["alice"], world["store_a"]) == 50
    assert world["gift"].stock == 1
    types = [entry.type for entry in db.scalars(select(PointLedger).order_by(PointLedger.id))]
    assert types == ["redeem", "refund"]


def test_other_store_admin_cannot_verify(db, world):
    _give_points(db, world["alice"], world["store_a"], 50)
    order = redeem.create_order(db, world["alice"], world["gift"].id)
    with pytest.raises(BusinessError, match="订单不存在"):
        redeem.verify_order(db, order.id, world["store_b"].id, world["admin_b"])
