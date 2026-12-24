from datetime import datetime

from sqlmodel import Field, SQLModel, UniqueConstraint

from app.auth.models import utcnow


class BlockedContent(SQLModel, table=True):
    """Content removed by the admin (e.g. after a copyright request) that imports must not bring back.

    kind: image (a picture URL) | acg (an ACG item id) | synopsis (an anime title whose synopsis was removed)
          | news_source (a source URL of a deleted news article)
    """

    __tablename__ = "blocked_content"
    __table_args__ = (UniqueConstraint("kind", "value"),)

    id: int | None = Field(default=None, primary_key=True)
    kind: str = Field(index=True)
    value: str
    label: str = ""  # what it was, for the admin list
    created_at: datetime = Field(default_factory=utcnow)
