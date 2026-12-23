from datetime import date as Date, datetime

from sqlmodel import Field, Relationship, SQLModel

from app.db import now


class Anime(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(unique=True, index=True)
    weekday: int = Field(index=True)
    latest_episode: str = ""
    last_updated_date: Date = Field(index=True)
    synopsis: str = ""
    official_url: str | None = None
    image_url: str | None = None
    premiere_date: Date | None = None
    first_seen_date: Date | None = None
    is_tracked: bool = False
    rating: int | None = None
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)

    platforms: list["AnimePlatform"] = Relationship(
        back_populates="anime", sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class AnimePlatform(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    anime_id: int = Field(foreign_key="anime.id", index=True)
    name: str
    url: str | None = None

    anime: Anime | None = Relationship(back_populates="platforms")
