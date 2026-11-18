from datetime import datetime

from sqlmodel import Field, SQLModel

from app.db import now


class IngestLog(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    type: str
    source: str
    date: str | None = None
    status: str
    count: int = 0
    message: str = ""
    received_at: datetime = Field(default_factory=now, index=True)
