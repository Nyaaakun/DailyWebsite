from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.urls import HttpsUrl, check_image_url
from app.inputs import InputModel

Kind = Literal["movie", "game", "book", "event", "concert", "goods"]
Region = Literal["tw", "jp"]
Status = Literal["scheduled", "delayed", "cancelled"]


class SourceIn(InputModel):
    name: str = Field(min_length=1, max_length=200)
    url: HttpsUrl


class AcgItemIn(InputModel):
    id: str = Field(min_length=3, max_length=120, pattern=r"^\S+$")
    kind: Kind
    title: str = Field(min_length=1, max_length=200)
    region: Region | None = "tw"
    starts_on: Date | None = None
    ends_on: Date | None = None
    sale_on: Date | None = None
    sale_note: str | None = Field(default="", max_length=100)
    date_note: str | None = Field(default="", max_length=100)
    status: Status | None = "scheduled"
    location: str | None = Field(default="", max_length=200)
    platforms: list[str] | None = Field(default=[], max_length=20)
    related: str | None = Field(default="", max_length=200)
    summary: str | None = Field(default="", max_length=2000)
    url: HttpsUrl | None = None
    image_url: str | None = None
    sources: list[SourceIn] | None = []

    @field_validator("image_url")
    @classmethod
    def _image(cls, v: str | None) -> str | None:
        # A bad image link only drops the image; it must not fail the whole file.
        try:
            return check_image_url(v) if v else None
        except ValueError:
            return None

    @model_validator(mode="after")
    def _dates(self):
        if self.starts_on and self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("ends_on 不能早於 starts_on")
        return self


class AcgIngest(InputModel):
    type: str = "acg"
    date: Date
    items: list[AcgItemIn] = Field(max_length=500)


class SourceOut(BaseModel):
    name: str
    url: str


class AcgItemOut(BaseModel):
    id: int
    kind: str
    region: str
    title: str
    starts_on: Date | None
    ends_on: Date | None
    sale_on: Date | None
    sale_note: str
    date_note: str
    status: str
    location: str
    platforms: list[str]
    related: str
    summary: str
    url: str | None
    image_url: str | None
    sources: list[SourceOut]
    is_tracked: bool
    related_tracked: bool


class AcgListOut(BaseModel):
    today: Date
    items: list[AcgItemOut]


class TrackIn(InputModel):
    is_tracked: bool
