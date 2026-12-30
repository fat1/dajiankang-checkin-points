"""操作日志写入。调用方负责提交事务。"""

from sqlalchemy.orm import Session

from app.models import AdminUser, AuditLog, Member


def audit_admin(
    db: Session, admin: AdminUser, action: str, *, store_id: int | None = None, target: str = "", detail: str = ""
) -> None:
    """记录一条后台管理员操作日志。"""
    db.add(
        AuditLog(
            actor_type="admin",
            actor_id=admin.id,
            actor_name=admin.username,
            action=action,
            store_id=store_id if store_id is not None else admin.store_id,
            target=target,
            detail=detail,
            ip=getattr(admin, "request_ip", ""),
        )
    )


def audit_member(
    db: Session, member: Member, action: str, *, store_id: int | None, target: str = "", detail: str = ""
) -> None:
    """记录一条会员操作日志。"""
    db.add(
        AuditLog(
            actor_type="member",
            actor_id=member.id,
            actor_name=member.nickname,
            action=action,
            store_id=store_id,
            target=target,
            detail=detail,
            ip=getattr(member, "request_ip", ""),
        )
    )
