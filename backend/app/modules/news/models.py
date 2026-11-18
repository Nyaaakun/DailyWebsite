from datetime import date as Date, datetime

from sqlmodel import Field, Relationship, SQLModel

from app.db import now


class NewsArticle(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    date: Date = Field(index=True)
    category: str = Field(index=True)
    order: int
    title: str
    summary: str = ""
    content: str
    analysis: str
    image_url: str | None = None
    created_at: datetime = Field(default_factory=now)

    sources: list["NewsSource"] = Relationship(
        back_populates="article", sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    )


class NewsSource(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    article_id: int = Field(foreign_key="newsarticle.id", index=True)
    name: str
    url: str

    article: NewsArticle | None = Relationship(back_populates="sources")
