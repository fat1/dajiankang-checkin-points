"""后台登录与账号自助。"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import audit_admin
from app.core.deps import ensure_admin_usable, get_current_admin
from app.core.security import create_token, hash_password, verify_password
from app.db import get_db
from app.models import AdminUser, Store

router = APIRouter(prefix="/admin/auth", tags=["后台-登录"])


def _admin_out(db: Session, admin: AdminUser) -> dict:
    store = db.get(Store, admin.store_id) if admin.store_id else None
    return {
        "id": admin.id,
        "username": admin.username,
        "role": admin.role,
        "store_id": admin.store_id,
        "store_name": store.name if store else None,
    }


class LoginIn(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)) -> dict:
    """账号密码登录。"""
    admin = db.scalar(select(AdminUser).where(AdminUser.username == body.username))
    if admin is None or not verify_password(body.password, admin.password_hash):
        raise HTTPException(400, "账号或密码错误")
    ensure_admin_usable(db, admin)
    audit_admin(db, admin, "登录后台")
    db.commit()
    return {"token": create_token(admin.id, "admin"), "user": _admin_out(db, admin)}


@router.get("/me")
def me(admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)) -> dict:
    """当前登录账号信息。"""
    return _admin_out(db, admin)


class PasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=6, max_length=64)


@router.post("/password")
def change_password(
    body: PasswordIn, admin: AdminUser = Depends(get_current_admin), db: Session = Depends(get_db)
) -> dict:
    """修改自己的密码。"""
    if not verify_password(body.old_password, admin.password_hash):
        raise HTTPException(400, "原密码错误")
    admin.password_hash = hash_password(body.new_password)
    audit_admin(db, admin, "修改密码")
    db.commit()
    return {"ok": True}
