from datetime import date as Date
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

from app.urls import WebUrl, check_image_url
from app.inputs import InputModel, strip_urls


class PlatformIn(InputModel):
    name: str = Field(min_length=1, max_length=100)
    url: WebUrl | None = None


def _no_urls(v: str | None) -> str | None:
    # Web addresses in a synopsis are removed; the official site has its own field.
    return strip_urls(v) if v else v


def _drop_bad_image(v: str | None) -> str | None:
    # A bad image link only drops the image; it must not fail the whole file.
    try:
        return check_image_url(v) if v else None
    except ValueError:
        return None


class AnimeItemIn(InputModel):
    title: str = Field(min_length=1, max_length=200)
    episode: Annotated[str, Field(max_length=50)] | int | None = ""
    synopsis: str | None = Field(default="", max_length=5000)
    official_url: WebUrl | None = None
    image_url: str | None = None
    premiere_date: Date | None = None
    platforms: list[PlatformIn] | None = []

    @field_validator("synopsis")
    @classmethod
    def _synopsis(cls, v: str | None) -> str | None:
        return _no_urls(v)

    @field_validator("image_url")
    @classmethod
    def _image(cls, v: str | None) -> str | None:
        return _drop_bad_image(v)


class AnimeInfoItemIn(InputModel):
    """Backfill for a show that already exists: no episode, never touches its weekday or update date."""

    title: str = Field(min_length=1, max_length=200)
    synopsis: str | None = Field(default="", max_length=5000)
    official_url: WebUrl | None = None
    image_url: str | None = None
    premiere_date: Date | None = None
    platforms: list[PlatformIn] | None = []

    @field_validator("synopsis")
    @classmethod
    def _synopsis(cls, v: str | None) -> str | None:
        return _no_urls(v)

    @field_validator("image_url")
    @classmethod
    def _image(cls, v: str | None) -> str | None:
        return _drop_bad_image(v)


class AnimeInfoIngest(InputModel):
    type: str = "anime_info"
    items: list[AnimeInfoItemIn] = Field(max_length=1000)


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
    image_url: str | None = None


class AnimeDetailOut(BaseModel):
    id: int
    title: str
    weekday: int
    latest_episode: str
    last_updated_date: Date
    synopsis: str
    official_url: str | None
    image_url: str | None = None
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
