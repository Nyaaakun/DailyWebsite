from datetime import datetime

from sqlmodel import Field, SQLModel

from app.auth.models import utcnow


class SiteSetting(SQLModel, table=True):
    __tablename__ = "site_setting"

    key: str = Field(primary_key=True)
    value: str = ""
    updated_at: datetime = Field(default_factory=utcnow)
    updated_by: str = ""
