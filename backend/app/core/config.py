from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyUrl


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # Core
    APP_NAME: str = "Health Insights Agent"
    API_V1_PREFIX: str = "/api/v1"

    # Security / Auth
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    ALGORITHM: str = "HS256"

    # Database
    DATABASE_URL: AnyUrl

    # AI / Groq
    GROQ_API_KEY: str

    # Rate limiting / usage
    DAILY_ANALYSIS_LIMIT: int = 15

    # PDF limits
    MAX_PDF_PAGES: int = 10
    MAX_UPLOAD_SIZE_MB: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()

