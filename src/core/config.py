# 环境变量及配置
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Mysql配置
    MYSQL_HOST: str
    MYSQL_PORT: int | None
    MYSQL_HOST_PORT: int
    MYSQL_DATABASE: str = "ecommerce"
    MYSQL_USER: str = "ecommerce"
    MYSQL_PASSWORD: str
    # 仅供 Docker 初始化数据库使用，应用连接不使用 root 账号。
    MYSQL_ROOT_PASSWORD: str | None = None

    # JWT配置
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # redis配置
    REDIS_HOST: str
    REDIS_PORT: int

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
