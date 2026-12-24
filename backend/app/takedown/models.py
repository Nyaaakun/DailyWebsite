from datetime import datetime

from sqlmodel import Field, SQLModel

from app.auth.models import utcnow


class TakedownRequest(SQLModel, table=True):
    """A rights holder's copyright / removal request, sent from the public form. Deleted a year after it is closed."""

    __tablename__ = "takedown_request"

    id: int | None = Field(default=None, primary_key=True)
    role: str  # owner | agent | other
    name: str
    email: str
    locations: str  # where on this site
    work: str  # their original work
    kind: str  # article | image | synopsis | other
    action: str  # remove | edit | credit
    note: str = ""
    ip: str = Field(default="", index=True)
    status: str = "pending"  # pending | done
    created_at: datetime = Field(default_factory=utcnow, index=True)
    handled_at: datetime | None = None
    resolution: str = ""  # what the admin did, e.g. which article was removed
