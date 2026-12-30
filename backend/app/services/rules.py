"""签到规则解析：全局统一规则 / 各门店自定义规则。"""

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.models import RULE_MODE_GLOBAL, GlobalConfig, Store


@dataclass(frozen=True)
class EffectiveRule:
    """某门店当前实际生效的签到规则。limit 为 0 表示不限。"""

    radius_m: int
    points_per_checkin: int
    daily_limit: int
    weekly_limit: int


def get_config(db: Session) -> GlobalConfig:
    """读取全局配置，不存在时创建默认配置。"""
    config = db.get(GlobalConfig, 1)
    if config is None:
        config = GlobalConfig(id=1)
        db.add(config)
        db.flush()
    return config


def resolve(config: GlobalConfig, store: Store) -> EffectiveRule:
    """按规则模式返回门店生效规则。"""
    source = config if config.rule_mode == RULE_MODE_GLOBAL else store
    return EffectiveRule(
        radius_m=source.radius_m,
        points_per_checkin=source.points_per_checkin,
        daily_limit=source.daily_limit,
        weekly_limit=source.weekly_limit,
    )
