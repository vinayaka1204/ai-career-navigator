from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Career Navigator"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = "dev-insecure-change-me-to-a-long-random-string-32chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "ai_career_navigator"

    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    DEFAULT_ADMIN_EMAIL: str = "admin@aicareernavigator.local"
    DEFAULT_ADMIN_PASSWORD: str = "ChangeMeAdmin123!"

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""

    LLM_PROVIDER: str = "openai"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str = ""
    HUGGINGFACE_API_TOKEN: str = ""
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    ENABLE_LOCAL_EMBEDDINGS: bool = True

    ADZUNA_APP_ID: str = ""
    ADZUNA_APP_KEY: str = ""
    ADZUNA_COUNTRIES: str = "in,us,gb"

    GREENHOUSE_BOARDS: str = "stripe,figma,discord,canonical,gitlab,mongodb"
    LEVER_BOARDS: str = "netflix,palantir,spotify,welocalize"
    ASHBY_BOARDS: str = "openai,linear,notion,ramp,vanta"

    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@aicareernavigator.local"
    SMTP_USE_TLS: bool = True

    RATE_LIMIT_PER_MINUTE: int = 120

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.BACKEND_CORS_ORIGINS.split(",") if o.strip()]

    @property
    def greenhouse_board_list(self) -> List[str]:
        return [b.strip() for b in self.GREENHOUSE_BOARDS.split(",") if b.strip()]

    @property
    def lever_board_list(self) -> List[str]:
        return [b.strip() for b in self.LEVER_BOARDS.split(",") if b.strip()]

    @property
    def ashby_board_list(self) -> List[str]:
        return [b.strip() for b in self.ASHBY_BOARDS.split(",") if b.strip()]

    @property
    def adzuna_country_list(self) -> List[str]:
        return [c.strip().lower() for c in self.ADZUNA_COUNTRIES.split(",") if c.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
