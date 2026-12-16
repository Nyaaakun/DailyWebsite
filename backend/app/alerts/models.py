from datetime import datetime

from sqlmodel import Field, SQLModel

from app.auth.models import utcnow


class AlertLog(SQLModel, table=True):
    """One row per distinct alert (level + content), used to throttle repeats."""

    __tablename__ = "alert_log"

    key: str = Field(primary_key=True)
    level: str
    content: str
    first_at: datetime = Field(default_factory=utcnow)
    last_at: datetime = Field(default_factory=utcnow)
    last_sent_at: datetime | None = None
    total: int = 1
    suppressed: int = 0
