"""FastAPI 依赖：身份认证与门店数据范围。"""

from fastapi import Depends, HTTPException, Query, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import decode_token
from app.db import get_db
from app.models import ROLE_HQ, AdminUser, Member, Store

_bearer = HTTPBearer(auto_error=False)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def get_current_member(
    request: Request,
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Member:
    """解析小程序令牌，返回当前会员；失败抛 401。"""
    member_id = decode_token(cred.credentials, "member") if cred else None
    member = db.get(Member, member_id) if member_id else None
    if member is None:
        raise HTTPException(401, "登录已失效，请重新登录")
    member.request_ip = _client_ip(request)
    return member


def get_current_admin(
    request: Request,
    cred: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> AdminUser:
    """解析后台令牌，返回当前管理员；账号或所属门店被停用时拒绝访问。"""
    admin_id = decode_token(cred.credentials, "admin") if cred else None
    admin = db.get(AdminUser, admin_id) if admin_id else None
    if admin is None:
        raise HTTPException(401, "登录已失效，请重新登录")
    ensure_admin_usable(db, admin)
    admin.request_ip = _client_ip(request)
    return admin


def ensure_admin_usable(db: Session, admin: AdminUser) -> None:
    """校验账号可用：账号启用，且门店管理员所属门店存在并启用。"""
    if not admin.enabled:
        raise HTTPException(403, "账号已被停用")
    if admin.role != ROLE_HQ:
        store = db.get(Store, admin.store_id) if admin.store_id else None
        if store is None or store.deleted or not store.enabled:
            raise HTTPException(403, "所属门店已被停用")


def require_hq(admin: AdminUser = Depends(get_current_admin)) -> AdminUser:
    """仅总管理员可访问。"""
    if admin.role != ROLE_HQ:
        raise HTTPException(403, "无权限访问")
    return admin


def scope_store_id(
    admin: AdminUser = Depends(get_current_admin),
    store_id: int | None = Query(None, description="仅总管理员有效；不传表示全部门店"),
) -> int | None:
    """返回本次请求的数据范围。

    门店管理员恒为自己的门店（忽略前端传参）；总管理员可指定门店或不指定（全部）。
    """
    if admin.role != ROLE_HQ:
        return admin.store_id
    return store_id


def require_store_id(scope: int | None = Depends(scope_store_id)) -> int:
    """要求必须落在某个具体门店上的操作（如新增礼品）。"""
    if scope is None:
        raise HTTPException(400, "请先选择门店")
    return scope


def paginate(db: Session, stmt, page: int, page_size: int) -> tuple[list, int]:
    """对查询语句分页，返回 (当前页行, 总数)。"""
    total = db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    rows = db.execute(stmt.limit(page_size).offset((page - 1) * page_size)).all()
    return rows, total
