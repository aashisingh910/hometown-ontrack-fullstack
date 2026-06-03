from functools import lru_cache
from pathlib import Path
from pydantic import Field, ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

    APP_NAME: str = "HomeTown Staff Backend"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/hometown_staff"

    MONGODB_URI: str | None = None
    MONGODB_DB_NAME: str = "ontrack_hometown"

    JWT_SECRET_KEY: str = Field("change-this-secret-in-production", env="JWT_SECRET")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    CORS_ORIGINS: str = "*"

    DEV_OTP: str = "123456"
    OTP_EXPIRE_MINUTES: int = 5

    BASE_URL: str = "http://localhost:8000"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

UPLOAD_PATH = Path(settings.UPLOAD_DIR)
UPLOAD_PATH.mkdir(parents=True, exist_ok=True)
(UPLOAD_PATH / "documents").mkdir(exist_ok=True)
(UPLOAD_PATH / "certificates").mkdir(exist_ok=True)
