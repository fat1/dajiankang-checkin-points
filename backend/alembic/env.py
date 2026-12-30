"""Alembic 迁移环境：数据库地址与模型元数据都取自应用本身。"""

from alembic import context

from app import models  # noqa: F401  导入以注册全部模型
from app.config import settings
from app.db import Base, engine

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式：只生成 SQL。"""
    context.configure(url=settings.database_url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """在线模式：直接在数据库上执行。"""
    with engine.connect() as connection:
        # render_as_batch 让 SQLite 也能执行修改表结构的迁移
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
