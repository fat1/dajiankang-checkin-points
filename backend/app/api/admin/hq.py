"""总管理员接口：门店管理、账号管理、全局规则、操作日志。"""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.admin.store_ops import StoreIn, store_out
from app.core.audit import audit_admin
from app.core.deps import paginate, require_hq
from app.core.security import hash_password
from app.core.timeutil import fmt
from app.db import get_db
from app.models import ROLE_HQ, ROLE_STORE, AdminUser, AuditLog, Store
from app.services import rules

router = APIRouter(prefix="/admin/hq", tags=["后台-总部"], dependencies=[Depends(require_hq)])


# ---------------------------------------------------------------- 门店


def _get_store(db: Session, store_id: int) -> Store:
    store = db.get(Store, store_id)
    if store is None or store.deleted:
        raise HTTPException(404, "门店不存在")
    return store


@router.get("/stores")
def list_stores(db: Session = Depends(get_db)) -> list[dict]:
    """全部门店。"""
    stores = db.scalars(select(Store).where(Store.deleted.is_(False)).order_by(Store.id)).all()
    result = [store_out(db, store) for store in stores]
    db.commit()
    return result


@router.post("/stores")
def create_store(body: StoreIn, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)) -> dict:
    """新增门店。"""
    store = Store(**body.model_dump())
    db.add(store)
    db.flush()
    audit_admin(db, admin, "新增门店", store_id=store.id, target=store.name, detail=body.model_dump_json())
    db.commit()
    return store_out(db, store)


class StoreAccessIn(BaseModel):
    enabled: bool


@router.put("/stores/{store_id}/access")
def set_store_access(
    store_id: int, body: StoreAccessIn, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)
) -> dict:
    """开启/关闭门店的系统使用权限（关闭后门店账号无法登录，小程序不再展示该门店）。"""
    store = _get_store(db, store_id)
    store.enabled = body.enabled
    audit_admin(db, admin, "开启门店系统权限" if body.enabled else "关闭门店系统权限", store_id=store.id, target=store.name)
    db.commit()
    return store_out(db, store)


@router.delete("/stores/{store_id}")
def delete_store(store_id: int, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)) -> dict:
    """删除门店（软删除，历史数据保留），同时停用该门店的全部账号。"""
    store = _get_store(db, store_id)
    store.deleted = True
    store.enabled = False
    db.execute(update(AdminUser).where(AdminUser.store_id == store_id).values(enabled=False))
    audit_admin(db, admin, "删除门店", store_id=store.id, target=store.name)
    db.commit()
    return {"ok": True}


class BatchRulesIn(BaseModel):
    """批量修改规则；值为 None 的字段不修改。"""

    store_ids: list[int] = Field(min_length=1)
    radius_m: int | None = Field(None, ge=10, le=5000)
    points_per_checkin: int | None = Field(None, ge=0, le=100000)
    daily_limit: int | None = Field(None, ge=0, le=100)
    weekly_limit: int | None = Field(None, ge=0, le=700)
    checkin_enabled: bool | None = None


@router.post("/stores/batch-rules")
def batch_rules(body: BatchRulesIn, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)) -> dict:
    """批量修改多家门店的签到规则、积分规则或签到开关。"""
    values = body.model_dump(exclude={"store_ids"}, exclude_none=True)
    if not values:
        raise HTTPException(400, "请至少填写一项要修改的规则")
    updated = db.execute(
        update(Store).where(Store.id.in_(body.store_ids), Store.deleted.is_(False)).values(**values)
    ).rowcount
    audit_admin(db, admin, "批量修改门店规则", detail=body.model_dump_json(exclude_none=True))
    db.commit()
    return {"updated": updated}


# ---------------------------------------------------------------- 账号


def _account_out(account: AdminUser, store_name: str | None) -> dict:
    return {
        "id": account.id,
        "username": account.username,
        "role": account.role,
        "store_id": account.store_id,
        "store_name": store_name,
        "enabled": account.enabled,
        "created_at": fmt(account.created_at),
    }


@router.get("/accounts")
def list_accounts(db: Session = Depends(get_db)) -> list[dict]:
    """全部后台账号。"""
    rows = db.execute(
        select(AdminUser, Store.name).outerjoin(Store, Store.id == AdminUser.store_id).order_by(AdminUser.id)
    ).all()
    return [_account_out(account, store_name) for account, store_name in rows]


class AccountCreateIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=64)
    role: str = Field(ROLE_STORE, pattern=f"^({ROLE_HQ}|{ROLE_STORE})$")
    store_id: int | None = None

    @model_validator(mode="after")
    def _store_required(self):
        if self.role == ROLE_STORE and self.store_id is None:
            raise ValueError("门店管理员必须选择所属门店")
        return self


@router.post("/accounts")
def create_account(body: AccountCreateIn, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)) -> dict:
    """新增账号。"""
    if db.scalar(select(AdminUser).where(AdminUser.username == body.username)):
        raise HTTPException(400, "账号已存在")
    store = _get_store(db, body.store_id) if body.role == ROLE_STORE else None
    account = AdminUser(
        username=body.username,
        password_hash=hash_password(body.password),
        role=body.role,
        store_id=store.id if store else None,
    )
    db.add(account)
    db.flush()
    audit_admin(db, admin, "新增账号", store_id=account.store_id, target=account.username)
    db.commit()
    return _account_out(account, store.name if store else None)


class AccountUpdateIn(BaseModel):
    """值为 None 的字段不修改。"""

    password: str | None = Field(None, min_length=6, max_length=64)
    enabled: bool | None = None
    store_id: int | None = None


@router.put("/accounts/{account_id}")
def update_account(
    account_id: int, body: AccountUpdateIn, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)
) -> dict:
    """编辑账号：重置密码、启停、调整所属门店。"""
    account = db.get(AdminUser, account_id)
    if account is None:
        raise HTTPException(404, "账号不存在")
    if account.id == admin.id and body.enabled is False:
        raise HTTPException(400, "不能停用当前登录的账号")
    changes = []
    if body.password is not None:
        account.password_hash = hash_password(body.password)
        changes.append("重置密码")
    if body.enabled is not None:
        account.enabled = body.enabled
        changes.append("启用" if body.enabled else "停用")
    if body.store_id is not None and account.role == ROLE_STORE:
        account.store_id = _get_store(db, body.store_id).id
        changes.append(f"所属门店改为#{body.store_id}")
    audit_admin(db, admin, "编辑账号", store_id=account.store_id, target=account.username, detail="、".join(changes))
    db.commit()
    store = db.get(Store, account.store_id) if account.store_id else None
    return _account_out(account, store.name if store else None)


@router.delete("/accounts/{account_id}")
def delete_account(account_id: int, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)) -> dict:
    """删除账号。"""
    account = db.get(AdminUser, account_id)
    if account is None:
        raise HTTPException(404, "账号不存在")
    if account.id == admin.id:
        raise HTTPException(400, "不能删除当前登录的账号")
    audit_admin(db, admin, "删除账号", store_id=account.store_id, target=account.username)
    db.delete(account)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------- 全局规则


class ConfigIn(BaseModel):
    rule_mode: str = Field(pattern="^(global|store)$")
    radius_m: int = Field(ge=10, le=5000)
    points_per_checkin: int = Field(ge=0, le=100000)
    daily_limit: int = Field(ge=0, le=100)
    weekly_limit: int = Field(ge=0, le=700)
    member_daily_total_limit: int = Field(ge=0, le=1000)
    max_accuracy_m: int = Field(ge=0, le=10000)
    phone_auth_enabled: bool
    points_expire_enabled: bool
    points_expire_days: int = Field(ge=1, le=3650)
    activity_start: datetime | None = None
    activity_end: datetime | None = None

    @model_validator(mode="after")
    def _activity_range(self):
        if self.activity_start and self.activity_end and self.activity_start >= self.activity_end:
            raise ValueError("活动结束时间必须晚于开始时间")
        return self


def _config_out(config) -> dict:
    data = {field: getattr(config, field) for field in ConfigIn.model_fields}
    data["activity_start"] = fmt(config.activity_start)
    data["activity_end"] = fmt(config.activity_end)
    return data


@router.get("/config")
def get_config(db: Session = Depends(get_db)) -> dict:
    """读取全局规则。"""
    config = rules.get_config(db)
    db.commit()
    return _config_out(config)


@router.put("/config")
def update_config(body: ConfigIn, admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)) -> dict:
    """保存全局规则。"""
    config = rules.get_config(db)
    for field, value in body.model_dump().items():
        if isinstance(value, datetime):
            value = value.replace(tzinfo=None)
        setattr(config, field, value)
    audit_admin(db, admin, "修改全局规则", detail=body.model_dump_json())
    db.commit()
    return _config_out(config)


# ---------------------------------------------------------------- 操作日志


@router.get("/audit-logs")
def audit_logs(
    store_id: int | None = None,
    keyword: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict:
    """操作日志查询。"""
    stmt = select(AuditLog).order_by(AuditLog.id.desc())
    if store_id is not None:
        stmt = stmt.where(AuditLog.store_id == store_id)
    if keyword:
        like = f"%{keyword.strip()}%"
        stmt = stmt.where(AuditLog.action.like(like) | AuditLog.actor_name.like(like) | AuditLog.target.like(like))
    rows, total = paginate(db, stmt, page, page_size)
    return {
        "total": total,
        "items": [
            {
                "id": log.id,
                "actor_type": log.actor_type,
                "actor_name": log.actor_name,
                "action": log.action,
                "store_id": log.store_id,
                "target": log.target,
                "detail": log.detail,
                "ip": log.ip,
                "created_at": fmt(log.created_at),
            }
            for (log,) in rows
        ],
    }
