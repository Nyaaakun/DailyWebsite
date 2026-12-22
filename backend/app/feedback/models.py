from datetime import datetime

from sqlmodel import Field, SQLModel

from app.auth.models import utcnow


class FeedbackLog(SQLModel, table=True):
    """When a user sent feedback, for the daily limit. The message itself is only in the mail."""

    __tablename__ = "feedback_log"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="app_user.id", index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)
