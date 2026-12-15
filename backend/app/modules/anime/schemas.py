from datetime import date as Date

from pydantic import BaseModel, Field

from app.urls import WebUrl


class PlatformIn(BaseModel):
    name: str = Field(min_length=1)
    url: WebUrl | None = None


class AnimeItemIn(BaseModel):
    title: str = Field(min_length=1)
    episode: str | int | None = ""
    synopsis: str | None = ""
    official_url: WebUrl | None = None
    premiere_date: Date | None = None
    platforms: list[PlatformIn] | None = []


class AnimeIngest(BaseModel):

    type: str = "anime"
    date: Date
    items: list[AnimeItemIn]


class PlatformOut(BaseModel):
    name: str
    url: str | None


class AnimeCardOut(BaseModel):
    id: int
    title: str
    latest_episode: str
    last_updated_date: Date
    is_tracked: bool
    is_stale: bool
    rating: int | None = None


class AnimeDetailOut(BaseModel):
    id: int
    title: str
    weekday: int
    latest_episode: str
    last_updated_date: Date
    synopsis: str
    official_url: str | None
    premiere_date: Date | None
    start_season: str
    is_tracked: bool
    rating: int | None
    platforms: list[PlatformOut]


class AnimeSearchOut(BaseModel):
    id: int
    title: str
    weekday: int
    latest_episode: str
    last_updated_date: Date
    is_tracked: bool


class TrackedSeasonOut(BaseModel):
    key: str
    label: str
    months: str
    items: list[AnimeCardOut]


class TrackedOut(BaseModel):
    total: int
    seasons: list[TrackedSeasonOut]


class WeekdayColumnOut(BaseModel):
    weekday: int
    latest_import_date: Date | None
    items: list[AnimeCardOut]


class ScheduleOut(BaseModel):
    today: Date
    today_weekday: int
    hide_after_days: int
    columns: list[WeekdayColumnOut]


class TrackIn(BaseModel):
    is_tracked: bool


class RatingIn(BaseModel):
    rating: int | None = Field(ge=1, le=5)
