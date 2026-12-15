from datetime import date as Date

from pydantic import BaseModel, Field

from app.urls import WebUrl


class SourceIn(BaseModel):
    name: str = Field(min_length=1)
    url: WebUrl


class ArticleIn(BaseModel):
    title: str = Field(min_length=1)
    summary: str = ""
    content: str = Field(min_length=1)
    analysis: str = Field(min_length=1)
    sources: list[SourceIn] = Field(min_length=1)
    image_url: WebUrl | None = None


class NewsIngest(BaseModel):

    type: str = "news"
    date: Date
    international: list[ArticleIn] = Field(max_length=10)
    tech: list[ArticleIn] = Field(max_length=10)


class SourceOut(BaseModel):
    name: str
    url: str


class ArticleSummaryOut(BaseModel):
    id: int
    date: Date
    category: str
    order: int
    title: str
    summary: str
    image_url: str | None


class ArticleOut(ArticleSummaryOut):
    content: str
    analysis: str
    sources: list[SourceOut]
    prev_id: int | None = None
    next_id: int | None = None
    prev_title: str | None = None
    next_title: str | None = None


class NewsDayOut(BaseModel):
    date: Date
    international: list[ArticleSummaryOut]
    tech: list[ArticleSummaryOut]


class NewsPageOut(BaseModel):
    days: list[NewsDayOut]
    page: int
    total_pages: int
