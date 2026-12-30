"""应用配置：从环境变量或 backend/.env 读取。"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """全部可配置项，字段名对应大写环境变量。"""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./dajiankang.db"
    jwt_secret: str = "change-me-in-production"
    jwt_expire_hours: int = 24 * 7
    wechat_appid: str = ""
    wechat_secret: str = ""
    init_admin_username: str = "admin"
    init_admin_password: str = "admin123"
    upload_dir: str = "uploads"
    cors_origins: str = "*"


settings = Settings()
