from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


class User(SQLModel, table=True):
    __tablename__ = "app_user"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    name: str = ""
    picture: str | None = None
    is_admin: bool = False
    created_at: datetime = Field(default_factory=utcnow)
    last_login_at: datetime = Field(default_factory=utcnow)


class UserSession(SQLModel, table=True):
    __tablename__ = "user_session"

    id: int | None = Field(default=None, primary_key=True)
    token_hash: str = Field(unique=True, index=True)
    user_id: int = Field(foreign_key="app_user.id", index=True)
    created_at: datetime = Field(default_factory=utcnow)
    expires_at: datetime = Field(index=True)


class UserAnime(SQLModel, table=True):
    __tablename__ = "user_anime"

    user_id: int = Field(foreign_key="app_user.id", primary_key=True)
    anime_id: int = Field(foreign_key="anime.id", primary_key=True, index=True)
    is_tracked: bool = False
    rating: int | None = None


class AllowedEmail(SQLModel, table=True):
    __tablename__ = "allowed_email"

    email: str = Field(primary_key=True)
    added_by: str = ""
    created_at: datetime = Field(default_factory=utcnow)


class AccessRequest(SQLModel, table=True):
    """Unknown Google account that tried to log in, waiting for an admin decision."""

    __tablename__ = "access_request"

    email: str = Field(primary_key=True)
    name: str = ""
    picture: str | None = None
    status: str = "pending"  # pending | rejected
    attempts: int = 1
    ip: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    last_attempt_at: datetime = Field(default_factory=utcnow)
