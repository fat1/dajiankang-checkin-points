"""接口级测试：登录、门店数据隔离、总部权限、小程序主流程。"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import STORE_LAT, STORE_LNG


@pytest.fixture()
def client(world):
    return TestClient(app)  # 不进入 lifespan，避免对测试库执行迁移


def _admin_headers(client, username):
    resp = client.post("/api/admin/auth/login", json={"username": username, "password": "pass123"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def _member_headers(client, code):
    resp = client.post("/api/mp/auth/login", json={"code": code})
    return {"Authorization": f"Bearer {resp.json()['token']}"}


def _checkin(client, headers, store_id, lat=STORE_LAT):
    body = {"store_id": store_id, "latitude": lat, "longitude": STORE_LNG, "accuracy": 30}
    return client.post("/api/mp/checkin", json=body, headers=headers).json()


def test_mini_program_flow(client, world):
    headers = _member_headers(client, "u1")
    store_a, gift = world["store_a"], world["gift"]

    stores = client.get("/api/mp/stores", params={"latitude": STORE_LAT, "longitude": STORE_LNG}, headers=headers).json()
    assert stores[0]["id"] == store_a.id and stores[0]["in_range"] and not stores[0]["checked_today"]

    assert _checkin(client, headers, store_a.id)["success"]
    assert _checkin(client, headers, store_a.id)["code"] == "DAILY_LIMIT"

    # 10 分不够兑换 20 分的礼品
    resp = client.post("/api/mp/orders", json={"gift_id": gift.id}, headers=headers)
    assert resp.status_code == 400 and "积分不足" in resp.json()["detail"]

    summary = client.get("/api/mp/me/summary", headers=headers).json()
    assert summary["total_checkins"] == 1 and summary["total_points"] == 10
    ledger = client.get("/api/mp/points/ledger", headers=headers).json()
    assert ledger["total"] == 1 and ledger["items"][0]["delta"] == 10


def test_store_admin_only_sees_own_store(client, world):
    store_a, store_b = world["store_a"], world["store_b"]
    member = _member_headers(client, "u1")
    _checkin(client, member, store_a.id)
    _checkin(client, member, store_b.id, lat=STORE_LAT + 1)

    admin_a = _admin_headers(client, "admin_a")
    # 即使显式传入 B 店 id，门店管理员也只能拿到本店数据
    rows = client.get("/api/admin/checkins", params={"store_id": store_b.id}, headers=admin_a).json()
    assert rows["total"] == 1 and rows["items"][0]["store_id"] == store_a.id
    assert client.get("/api/admin/store", params={"store_id": store_b.id}, headers=admin_a).json()["id"] == store_a.id
    assert client.get("/api/admin/stats/overview", headers=admin_a).json()["total_checkins"] == 1

    hq = _admin_headers(client, "hq")
    assert client.get("/api/admin/checkins", headers=hq).json()["total"] == 2
    assert client.get("/api/admin/checkins", params={"store_id": store_b.id}, headers=hq).json()["total"] == 1
    assert len(client.get("/api/admin/stats/store-compare", headers=hq).json()) == 2


def test_store_admin_cannot_use_hq_api_or_edit_other_store_gift(client, world):
    admin_b = _admin_headers(client, "admin_b")
    assert client.get("/api/admin/hq/stores", headers=admin_b).status_code == 403
    assert client.get("/api/admin/stats/store-compare", headers=admin_b).status_code == 403
    body = {"name": "x", "points_cost": 1, "stock": 1}
    assert client.put(f"/api/admin/gifts/{world['gift'].id}", json=body, headers=admin_b).status_code == 404


def test_disabled_store_blocks_login_and_token(client, world):
    admin_a = _admin_headers(client, "admin_a")
    hq = _admin_headers(client, "hq")
    resp = client.put(f"/api/admin/hq/stores/{world['store_a'].id}/access", json={"enabled": False}, headers=hq)
    assert resp.status_code == 200
    assert client.get("/api/admin/members", headers=admin_a).status_code == 403
    resp = client.post("/api/admin/auth/login", json={"username": "admin_a", "password": "pass123"})
    assert resp.status_code == 403


def test_member_token_rejected_by_admin_api(client, world):
    member = _member_headers(client, "u1")
    assert client.get("/api/admin/members", headers=member).status_code == 401
    assert client.get("/api/admin/members").status_code == 401


def test_exports_and_report(client, world):
    member = _member_headers(client, "u1")
    _checkin(client, member, world["store_a"].id)
    hq = _admin_headers(client, "hq")
    for path in ("members", "checkins", "points", "orders", "stats/report"):
        resp = client.get(f"/api/admin/{path}/export", headers=hq)
        assert resp.status_code == 200 and resp.content[:2] == b"PK", path
    report = client.get("/api/admin/stats/report", params={"period": "month"}, headers=hq).json()
    assert report[0]["checkins"] == 1 and report[0]["members"] == 1
