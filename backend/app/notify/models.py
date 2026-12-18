from datetime import date as Date, datetime

from sqlmodel import Field, SQLModel

from app.auth.models import utcnow

KINDS = ("news", "anime", "acg")


class Subscription(SQLModel, table=True):
    __tablename__ = "subscription"

    user_id: int = Field(foreign_key="app_user.id", primary_key=True)
    kind: str = Field(primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class NotificationLog(SQLModel, table=True):
    __tablename__ = "notification_log"

    user_id: int = Field(foreign_key="app_user.id", primary_key=True)
    kind: str = Field(primary_key=True)
    ref_date: Date = Field(primary_key=True)
    sent_at: datetime = Field(default_factory=utcnow)
