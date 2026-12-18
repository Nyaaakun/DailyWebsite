import os
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
ON_VERCEL = bool(os.environ.get("VERCEL"))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'app.db').as_posix()}"

    inbox_dir: Path = ROOT_DIR / "inbox"

    ingest_api_key: str = ""
    # Can only switch maintenance mode ON (an emergency stop); turning it off needs an admin.
    maintenance_key: str = ""
    # Vercel Cron sends "Authorization: Bearer <CRON_SECRET>" to /api/monitor/daily-check.
    cron_secret: str = ""
    # More /api requests than this in one minute on one server instance = critical alert.
    flood_requests_per_minute: int = 300
    require_ingest_key: bool = ON_VERCEL

    anime_hide_after_days: int = 30

    frontend_dist: Path = ROOT_DIR / "frontend" / "dist"
    google_client_id: str = ""
    google_client_secret: str = ""
    session_days: int = 90
    apps_script_url: str = ""
    apps_script_secret: str = ""
    # Google Safe Browsing key: imported ACG links listed as malicious are dropped.
    safe_browsing_api_key: str = ""
    public_url: str = (
        f"https://{os.environ['VERCEL_PROJECT_PRODUCTION_URL']}" if os.environ.get("VERCEL_PROJECT_PRODUCTION_URL") else ""
    )

    @field_validator("public_url")
    @classmethod
    def _strip_slash(cls, v: str) -> str:
        return v.strip().rstrip("/")

    @field_validator("database_url")
    @classmethod
    def _use_psycopg(cls, v: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v.removeprefix(prefix)
        return v


settings = Settings()
