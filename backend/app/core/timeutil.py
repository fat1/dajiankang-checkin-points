"""时间工具：全系统统一使用 Asia/Shanghai 的本地时间（不带时区信息）存储。"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

CN_TZ = ZoneInfo("Asia/Shanghai")


def now_cn() -> datetime:
    """返回当前北京时间（naive datetime）。"""
    return datetime.now(CN_TZ).replace(tzinfo=None)


def week_start(day: date) -> date:
    """返回 day 所在自然周的周一。"""
    return day - timedelta(days=day.weekday())


def fmt(value: datetime | None) -> str | None:
    """把时间格式化为 'YYYY-MM-DD HH:MM:SS'，None 原样返回。"""
    return value.strftime("%Y-%m-%d %H:%M:%S") if value else None
