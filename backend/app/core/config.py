from pathlib import Path
from secrets import token_urlsafe
from typing import Literal

from dotenv import load_dotenv
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(case_sensitive=True, hide_input_in_errors=True, env_ignore_empty=True)

    PROJECT_NAME: str = "NeuroStackX"
    API_V1_STR: str = "/api"
    ENVIRONMENT: Literal["development", "production"] = "development"
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]
    ENABLE_DEMO_TOOLS: bool = False
    ENABLE_BACKGROUND_JOBS: bool = False
    ENABLE_WAREHOUSE_OS: bool = True
    WAREHOUSE_OS_SEED_CATALOG: bool = False
    WAREHOUSE_OS_DATABASE_URL: str = ""
    DATABASE_URL: str = ""
    DATA_DIR: Path | None = None
    WAREHOUSE_OS_YOLO_PATH: str = ""
    WAREHOUSE_OS_OCR_PATH: str = ""
    WAREHOUSE_OS_OCR_DOWNLOAD: bool = False
    PUBLIC_SITE_URL: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = ""
    DATABASE_MODE: Literal["auto", "mysql", "postgresql", "sqlite"] = "auto"
    SQLITE_PATH: Path | None = None
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, ge=1, le=1440)
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_HOST: str = "localhost"
    DB_PORT: int = Field(default=3306, ge=1, le=65535)
    DB_NAME: str = "warehouse_db"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    @model_validator(mode="after")
    def validate_environment(self):
        if self.is_production:
            if len(self.SECRET_KEY) < 32 or self.SECRET_KEY.startswith(("replace-", "change-me", "supersecret")):
                raise ValueError("Set a unique, randomly generated SECRET_KEY for production.")
            if self.DATABASE_MODE == "sqlite":
                raise ValueError("Configure a server database for production.")
            if self.DATABASE_URL:
                try:
                    url = make_url(self.DATABASE_URL)
                except Exception:
                    raise ValueError("Set a valid server DATABASE_URL.") from None
                if url.get_backend_name() not in {"postgres", "postgresql"} or not (url.host and url.password and url.database):
                    raise ValueError("Set DATABASE_URL to a dedicated PostgreSQL connection.")
                if url.query.get("sslmode") not in {"require", "verify-ca", "verify-full"}:
                    raise ValueError("Connect to production PostgreSQL over TLS.")
            elif self.DATABASE_MODE == "postgresql" or self.DB_USER.lower() == "root" or not self.DB_PASSWORD:
                raise ValueError("Configure PostgreSQL or a dedicated MySQL database account for production.")
            if self.ENABLE_WAREHOUSE_OS:
                state_url = self.WAREHOUSE_OS_DATABASE_URL or self.DATABASE_URL
                if not state_url.startswith(("postgres://", "postgresql://", "postgresql+psycopg://", "postgresql+asyncpg://")):
                    raise ValueError("Configure persistent PostgreSQL storage for Warehouse OS in production.")
            if any(not origin.startswith("https://") or "*" in origin for origin in self.CORS_ORIGINS):
                raise ValueError("Use explicit HTTPS origins or an empty CORS_ORIGINS list in production.")
            if self.ENABLE_DEMO_TOOLS:
                raise ValueError("Demo tools are only available in development.")
            if self.SMTP_HOST and not self.PUBLIC_SITE_URL.startswith("https://"):
                raise ValueError("Use a public HTTPS site URL for recovery emails.")
        elif not self.SECRET_KEY:
            self.SECRET_KEY = token_urlsafe(48)
        return self


settings = Settings()
