"""ORM 模型定义。"""

from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.timeutil import now_cn
from app.db import Base

# 管理员角色
ROLE_HQ = "hq"
ROLE_STORE = "store"

# 签到状态
CHECKIN_SUCCESS = "success"
CHECKIN_FAILED = "failed"

# 积分流水类型
LEDGER_CHECKIN = "checkin"
LEDGER_REDEEM = "redeem"
LEDGER_REFUND = "refund"
LEDGER_EXPIRE = "expire"

# 兑换订单状态
ORDER_PENDING = "pending"
ORDER_VERIFIED = "verified"
ORDER_VOID = "void"

# 规则模式
RULE_MODE_GLOBAL = "global"
RULE_MODE_STORE = "store"


class Store(Base):
    """门店。"""

    __tablename__ = "store"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    address: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(30), default="")
    latitude: Mapped[float] = mapped_column(Float)  # GCJ-02
    longitude: Mapped[float] = mapped_column(Float)
    radius_m: Mapped[int] = mapped_column(Integer, default=100)
    points_per_checkin: Mapped[int] = mapped_column(Integer, default=10)
    daily_limit: Mapped[int] = mapped_column(Integer, default=1)  # 0 表示不限
    weekly_limit: Mapped[int] = mapped_column(Integer, default=0)  # 0 表示不限
    checkin_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)  # 系统使用权限
    deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn)


class AdminUser(Base):
    """后台账号：总管理员(hq) 或门店管理员(store)。"""

    __tablename__ = "admin_user"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(10))
    store_id: Mapped[int | None] = mapped_column(ForeignKey("store.id"), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn)


class Member(Base):
    """小程序会员（全品牌唯一，以 openid 标识）。"""

    __tablename__ = "member"

    id: Mapped[int] = mapped_column(primary_key=True)
    openid: Mapped[str] = mapped_column(String(64), unique=True)
    nickname: Mapped[str] = mapped_column(String(64), default="")
    avatar_url: Mapped[str] = mapped_column(String(255), default="")
    phone: Mapped[str] = mapped_column(String(20), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn)


class StoreMember(Base):
    """会员在某门店的积分账户与签到统计（积分按门店独立）。"""

    __tablename__ = "store_member"
    __table_args__ = (UniqueConstraint("member_id", "store_id", name="uq_store_member"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("member.id"), index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("store.id"), index=True)
    points: Mapped[int] = mapped_column(Integer, default=0)
    checkin_count: Mapped[int] = mapped_column(Integer, default=0)
    first_checkin_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_checkin_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class CheckinRecord(Base):
    """签到记录，成功与失败都保留。

    daily_seq 仅成功记录有值（当日第几次成功签到），配合唯一约束防止并发重复签到。
    """

    __tablename__ = "checkin_record"
    __table_args__ = (
        UniqueConstraint("member_id", "store_id", "checkin_date", "daily_seq", name="uq_checkin_daily_seq"),
        Index("ix_checkin_store_date", "store_id", "checkin_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("member.id"), index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("store.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn)
    checkin_date: Mapped[date] = mapped_column(Date)
    daily_seq: Mapped[int | None] = mapped_column(Integer, nullable=True)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    distance_m: Mapped[float] = mapped_column(Float)
    points: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(10))
    fail_reason: Mapped[str] = mapped_column(String(100), default="")


class PointLedger(Base):
    """积分流水。"""

    __tablename__ = "point_ledger"
    __table_args__ = (Index("ix_ledger_store_time", "store_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("member.id"), index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("store.id"))
    type: Mapped[str] = mapped_column(String(10))
    delta: Mapped[int] = mapped_column(Integer)
    balance_after: Mapped[int] = mapped_column(Integer)
    ref_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    remark: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn)


class Gift(Base):
    """门店礼品。"""

    __tablename__ = "gift"

    id: Mapped[int] = mapped_column(primary_key=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("store.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    image_url: Mapped[str] = mapped_column(String(255), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    points_cost: Mapped[int] = mapped_column(Integer)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    on_shelf: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn)


class RedeemOrder(Base):
    """礼品兑换订单；礼品名称与积分在下单时快照。"""

    __tablename__ = "redeem_order"
    __table_args__ = (Index("ix_order_store_time", "store_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    order_no: Mapped[str] = mapped_column(String(32), unique=True)
    member_id: Mapped[int] = mapped_column(ForeignKey("member.id"), index=True)
    store_id: Mapped[int] = mapped_column(ForeignKey("store.id"))
    gift_id: Mapped[int] = mapped_column(ForeignKey("gift.id"))
    gift_name: Mapped[str] = mapped_column(String(100))
    gift_image: Mapped[str] = mapped_column(String(255), default="")
    points_cost: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(10), default=ORDER_PENDING)
    verify_code: Mapped[str] = mapped_column(String(12), index=True)
    operator_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn)
    handled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class GlobalConfig(Base):
    """全局配置，仅一行（id=1）。"""

    __tablename__ = "global_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    rule_mode: Mapped[str] = mapped_column(String(10), default=RULE_MODE_STORE)
    radius_m: Mapped[int] = mapped_column(Integer, default=100)
    points_per_checkin: Mapped[int] = mapped_column(Integer, default=10)
    daily_limit: Mapped[int] = mapped_column(Integer, default=1)
    weekly_limit: Mapped[int] = mapped_column(Integer, default=0)
    # 单用户每日跨门店总签到次数上限，0 表示不限
    member_daily_total_limit: Mapped[int] = mapped_column(Integer, default=0)
    # 允许的最大定位误差（米），0 表示不校验
    max_accuracy_m: Mapped[int] = mapped_column(Integer, default=500)
    phone_auth_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    points_expire_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    points_expire_days: Mapped[int] = mapped_column(Integer, default=365)
    activity_start: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    activity_end: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AuditLog(Base):
    """操作日志。"""

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    actor_type: Mapped[str] = mapped_column(String(10))  # admin / member
    actor_id: Mapped[int] = mapped_column(Integer)
    actor_name: Mapped[str] = mapped_column(String(64), default="")
    action: Mapped[str] = mapped_column(String(50))
    store_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    target: Mapped[str] = mapped_column(String(100), default="")
    detail: Mapped[str] = mapped_column(Text, default="")
    ip: Mapped[str] = mapped_column(String(45), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now_cn, index=True)
