from datetime import date as Date, datetime

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from app.auth.models import utcnow

KINDS = ("movie", "game", "book", "event", "concert", "goods")
REGIONS = ("tw", "jp")
STATUSES = ("scheduled", "delayed", "cancelled")


class AcgItem(SQLModel, table=True):
    __tablename__ = "acg_item"

    id: int | None = Field(default=None, primary_key=True)
    key: str = Field(unique=True, index=True)  # stable id given by the producer
    kind: str = Field(index=True)
    region: str = "tw"
    title: str
    starts_on: Date | None = Field(default=None, index=True)
    ends_on: Date | None = None
    sale_on: Date | None = None  # ticket / pre-order sale date
    sale_note: str = ""
    date_note: str = ""
    status: str = "scheduled"
    location: str = ""
    platforms: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False, default=list))
    related: str = ""
    summary: str = ""
    url: str | None = None
    image_url: str | None = None
    sources: list[dict] = Field(default_factory=list, sa_column=Column(JSON, nullable=False, default=list))
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class AcgTrack(SQLModel, table=True):
    """Items a user tracks; they get a reminder mail the day before."""

    __tablename__ = "acg_track"

    user_id: int = Field(foreign_key="app_user.id", primary_key=True)
    item_id: int = Field(foreign_key="acg_item.id", primary_key=True, index=True)
    created_at: datetime = Field(default_factory=utcnow)
