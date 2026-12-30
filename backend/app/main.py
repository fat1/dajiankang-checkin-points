"""应用入口。启动方式（在 backend 目录下）：uvicorn app.main:app --reload"""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select

from app.api import mp
from app.api.admin import auth, hq, stats, store_ops
from app.config import settings
from app.core.errors import BusinessError
from app.core.security import hash_password
from app.db import SessionLocal
from app.models import ROLE_HQ, AdminUser
from app.services import rules

logger = logging.getLogger("uvicorn.error")
BACKEND_DIR = Path(__file__).resolve().parent.parent


def run_migrations() -> None:
    """把数据库结构升级到最新版本。"""
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")


def seed_initial_data() -> None:
    """确保存在全局配置和一个总管理员账号。"""
    with SessionLocal() as db:
        rules.get_config(db)
        if db.scalar(select(AdminUser).where(AdminUser.role == ROLE_HQ)) is None:
            db.add(
                AdminUser(
                    username=settings.init_admin_username,
                    password_hash=hash_password(settings.init_admin_password),
                    role=ROLE_HQ,
                )
            )
            logger.warning("已创建初始总管理员账号 %s，请登录后尽快修改密码", settings.init_admin_username)
        db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    run_migrations()
    seed_initial_data()
    if not settings.wechat_appid:
        logger.warning("未配置 WECHAT_APPID：小程序登录处于开发模式，请勿用于生产环境")
    yield


app = FastAPI(title="大健康多门店签到积分兑换系统", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(BusinessError)
async def business_error_handler(request: Request, exc: BusinessError) -> JSONResponse:
    """业务错误统一返回 400，格式与 HTTPException 一致。"""
    return JSONResponse({"detail": exc.message}, status_code=400)


for module in (mp, auth, store_ops, stats, hq):
    app.include_router(module.router, prefix="/api")

Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.upload_dir), name="uploads")
