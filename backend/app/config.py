"""
Centralized application configuration.
Uses pydantic-settings for environment variable support.
Swap DATABASE_URL to a PostgreSQL URI for production.
"""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Folio Portfolio Aggregator"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = True

    # Database — defaults to local SQLite; set env var for Postgres
    # e.g. DATABASE_URL=postgresql+asyncpg://user:pass@localhost/folio
    DATABASE_URL: str = f"sqlite+aiosqlite:///{Path(__file__).resolve().parent.parent / 'data' / 'folio.db'}"

    # CORS
    ALLOWED_ORIGINS: list[str] = ["*"]

    # Export directory
    EXPORT_DIR: Path = Path(__file__).resolve().parent.parent / "data" / "exports"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Ensure directories exist
settings.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
(Path(__file__).resolve().parent.parent / "data").mkdir(parents=True, exist_ok=True)
