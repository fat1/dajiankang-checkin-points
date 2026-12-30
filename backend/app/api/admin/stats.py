"""后台统计接口。"""

from datetime import date, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import require_hq, scope_store_id
from app.core.timeutil import now_cn
from app.db import get_db
from app.models import AdminUser
from app.services import stats
from app.services.export import xlsx_response

router = APIRouter(prefix="/admin/stats", tags=["后台-统计"])

Period = Literal["day", "week", "month", "year"]
PERIOD_TEXT = {"day": "日", "week": "周", "month": "月", "year": "年"}


@router.get("/overview")
def overview(scope: int | None = Depends(scope_store_id), db: Session = Depends(get_db)) -> dict:
    """核心指标卡片。"""
    return stats.overview(db, scope)


@router.get("/trend")
def trend(
    days: int = Query(30, ge=7, le=365), scope: int | None = Depends(scope_store_id), db: Session = Depends(get_db)
) -> list[dict]:
    """每日趋势。"""
    return stats.trend(db, scope, days)


@router.get("/hot-gifts")
def hot_gifts(scope: int | None = Depends(scope_store_id), db: Session = Depends(get_db)) -> list[dict]:
    """热门兑换礼品。"""
    return stats.hot_gifts(db, scope)


@router.get("/store-compare")
def store_compare(admin: AdminUser = Depends(require_hq), db: Session = Depends(get_db)) -> list[dict]:
    """各门店数据对比（仅总管理员）。"""
    return stats.store_compare(db)


def _report_range(start_date: date | None, end_date: date | None) -> tuple[date, date]:
    """报表默认取最近一年。"""
    end = end_date or now_cn().date()
    start = start_date or end - timedelta(days=364)
    return start, end


@router.get("/report")
def report(
    period: Period = "day",
    start_date: date | None = None,
    end_date: date | None = None,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
) -> list[dict]:
    """日/周/月/年报表。"""
    start, end = _report_range(start_date, end_date)
    return stats.report(db, scope, period, start, end)


@router.get("/report/export")
def export_report(
    period: Period = "day",
    start_date: date | None = None,
    end_date: date | None = None,
    scope: int | None = Depends(scope_store_id),
    db: Session = Depends(get_db),
):
    """导出报表。"""
    start, end = _report_range(start_date, end_date)
    rows = stats.report(db, scope, period, start, end)
    return xlsx_response(
        f"{PERIOD_TEXT[period]}报表",
        ["周期", "签到次数", "签到人数", "发放积分", "兑换礼品数", "消耗积分"],
        (
            [row["period"], row["checkins"], row["members"], row["points_issued"], row["redeemed"], row["points_consumed"]]
            for row in rows
        ),
    )
