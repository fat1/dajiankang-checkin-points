"""密码哈希与 JWT。"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from app.config import settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """返回 bcrypt 哈希后的密码。"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """校验明文密码是否与哈希匹配。"""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_token(subject_id: int, kind: str) -> str:
    """签发登录令牌。

    参数:
        subject_id: 会员或管理员 id
        kind: 'member' 或 'admin'，用于区分两类令牌，防止混用
    """
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expire_hours)
    return jwt.encode({"sub": str(subject_id), "kind": kind, "exp": expire}, settings.jwt_secret, ALGORITHM)


def decode_token(token: str, kind: str) -> int | None:
    """解析令牌并返回主体 id；令牌无效、过期或类型不符时返回 None。"""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None
    if payload.get("kind") != kind:
        return None
    return int(payload["sub"])
