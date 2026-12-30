"""签到规则测试。"""

from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.models import RULE_MODE_GLOBAL, CheckinRecord, PointLedger
from app.services import rules
from app.services.checkin import perform_checkin
from tests.conftest import STORE_LAT, STORE_LNG

MONDAY = datetime(2026, 11, 23, 10, 0, 0)


def _checkin(db, world, member="alice", store="store_a", lat=STORE_LAT, now=MONDAY, accuracy=20.0):
    return perform_checkin(db, world[member], world[store].id, lat, STORE_LNG, accuracy, now=now)


def test_checkin_in_range_grants_points(db, world):
    result = _checkin(db, world)
    assert result.success
    assert (result.points_awarded, result.checkin_count, result.balance) == (10, 1, 10)
    ledger = db.scalars(select(PointLedger)).all()
    assert [(entry.delta, entry.balance_after) for entry in ledger] == [(10, 10)]


def test_checkin_out_of_range_fails_and_is_recorded(db, world):
    result = _checkin(db, world, lat=STORE_LAT + 0.002)  # 约 222 米
    assert not result.success
    assert result.code == "OUT_OF_RANGE"
    assert result.message == "不在门店范围内，签到失败"
    record = db.scalars(select(CheckinRecord)).one()
    assert record.status == "failed" and record.points == 0
    assert db.scalar(select(func.count()).select_from(PointLedger)) == 0


def test_daily_limit_blocks_second_checkin_same_day(db, world):
    assert _checkin(db, world).success
    second = _checkin(db, world, now=MONDAY + timedelta(hours=3))
    assert not second.success and second.code == "DAILY_LIMIT"
    assert second.balance == 10
    assert _checkin(db, world, now=MONDAY + timedelta(days=1)).success


def test_weekly_limit(db, world):
    world["store_a"].weekly_limit = 2
    db.commit()
    assert _checkin(db, world, now=MONDAY).success
    assert _checkin(db, world, now=MONDAY + timedelta(days=1)).success
    third = _checkin(db, world, now=MONDAY + timedelta(days=2))
    assert not third.success and third.code == "WEEKLY_LIMIT"
    assert _checkin(db, world, now=MONDAY + timedelta(days=7)).success


def test_points_are_separate_per_store(db, world):
    assert _checkin(db, world, store="store_a").balance == 10
    result_b = _checkin(db, world, store="store_b", lat=STORE_LAT + 1)
    assert result_b.success and result_b.balance == 5


def test_global_rule_mode_overrides_store_rule(db, world):
    config = rules.get_config(db)
    config.rule_mode = RULE_MODE_GLOBAL
    config.points_per_checkin = 30
    config.radius_m = 300
    db.commit()
    result = _checkin(db, world, lat=STORE_LAT + 0.002)  # 门店半径 100 米之外，全局半径 300 米之内
    assert result.success and result.points_awarded == 30


def test_member_daily_total_limit_across_stores(db, world):
    config = rules.get_config(db)
    config.member_daily_total_limit = 1
    db.commit()
    assert _checkin(db, world, store="store_a").success
    result = _checkin(db, world, store="store_b", lat=STORE_LAT + 1)
    assert not result.success and result.code == "DAILY_TOTAL_LIMIT"


def test_checkin_closed_and_low_accuracy(db, world):
    low = _checkin(db, world, accuracy=5000.0)
    assert not low.success and low.code == "LOW_ACCURACY"
    world["store_a"].checkin_enabled = False
    db.commit()
    closed = _checkin(db, world)
    assert not closed.success and closed.code == "CHECKIN_CLOSED"


def test_activity_window(db, world):
    config = rules.get_config(db)
    config.activity_start = MONDAY + timedelta(days=1)
    db.commit()
    result = _checkin(db, world)
    assert not result.success and result.code == "ACTIVITY_INACTIVE"
