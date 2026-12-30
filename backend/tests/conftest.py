"""测试夹具：使用独立的临时 SQLite 数据库，每个测试前重建表。"""

import os
import tempfile
from pathlib import Path

_DB_FILE = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_DB_FILE.as_posix()}"
os.environ["WECHAT_APPID"] = ""

import pytest  # noqa: E402

from app.core.security import hash_password  # noqa: E402
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.models import ROLE_HQ, ROLE_STORE, AdminUser, Gift, Member, Store  # noqa: E402

# 门店坐标；纬度每 0.001 度约 111 米
STORE_LAT, STORE_LNG = 31.2304, 121.4737


@pytest.fixture()
def db():
    """干净的数据库会话。"""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        yield session


@pytest.fixture()
def world(db):
    """基础数据：两家门店、各一个门店管理员、一个总管理员、两个会员、A 店一件礼品。"""
    store_a = Store(name="A店", latitude=STORE_LAT, longitude=STORE_LNG, radius_m=100, points_per_checkin=10)
    store_b = Store(name="B店", latitude=STORE_LAT + 1, longitude=STORE_LNG, radius_m=100, points_per_checkin=5)
    db.add_all([store_a, store_b])
    db.flush()
    password_hash = hash_password("pass123")
    hq_admin = AdminUser(username="hq", password_hash=password_hash, role=ROLE_HQ)
    admin_a = AdminUser(username="admin_a", password_hash=password_hash, role=ROLE_STORE, store_id=store_a.id)
    admin_b = AdminUser(username="admin_b", password_hash=password_hash, role=ROLE_STORE, store_id=store_b.id)
    alice = Member(openid="alice", nickname="Alice")
    bob = Member(openid="bob", nickname="Bob")
    gift = Gift(store_id=store_a.id, name="保温杯", points_cost=20, stock=1)
    db.add_all([hq_admin, admin_a, admin_b, alice, bob, gift])
    db.commit()
    return {
        "store_a": store_a,
        "store_b": store_b,
        "hq": hq_admin,
        "admin_a": admin_a,
        "admin_b": admin_b,
        "alice": alice,
        "bob": bob,
        "gift": gift,
    }
