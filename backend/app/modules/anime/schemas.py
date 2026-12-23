from datetime import date as Date
from typing import Annotated

from pydantic import BaseModel, Field

from app.urls import WebUrl
from app.inputs import InputModel


class PlatformIn(InputModel):
    name: str = Field(min_length=1, max_length=100)
    url: WebUrl | None = None


class AnimeItemIn(InputModel):
    title: str = Field(min_length=1, max_length=200)
    episode: Annotated[str, Field(max_length=50)] | int | None = ""
    synopsis: str | None = Field(default="", max_length=5000)
    official_url: WebUrl | None = None
    premiere_date: Date | None = None
    platforms: list[PlatformIn] | None = []


class AnimeIngest(InputModel):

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
    avg_rating: float | None = None  # everyone's ratings, rounded to one decimal
    rating_count: int = 0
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


class TrackIn(InputModel):
    is_tracked: bool


class RatingIn(InputModel):
    rating: int | None = Field(ge=1, le=5)
