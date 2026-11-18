from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'app.db').as_posix()}"

    inbox_dir: Path = ROOT_DIR / "inbox"
    inbox_poll_seconds: int = 10

    ingest_api_key: str = ""

    anime_hide_after_days: int = 30

    frontend_dist: Path = ROOT_DIR / "frontend" / "dist"


settings = Settings()
