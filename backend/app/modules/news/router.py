from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.auth.deps import current_user
from app.db import get_session
from app.modules.news import service
from app.modules.news.schemas import ArticleOut, ArticleSummaryOut, NewsPageOut

router = APIRouter(prefix="/api/news", tags=["news"], dependencies=[Depends(current_user)])


@router.get("", response_model=NewsPageOut)
def list_news(
    page: int = Query(1, ge=1),
    days_per_page: int = Query(7, ge=1, le=31),
    session: Session = Depends(get_session),
):
    return service.list_days(session, page, days_per_page)


@router.get("/search", response_model=list[ArticleSummaryOut])
def search_news(
    q: str = Query("", max_length=100),
    limit: int = Query(30, ge=1, le=50),
    session: Session = Depends(get_session),
):
    return service.search(session, q, limit)


# Shown on the page as is (also used by the page to tell "gone" from "network problem").
NOT_FOUND = "找不到這篇新聞"


@router.get("/{article_id}", response_model=ArticleOut)
def get_news(article_id: int, session: Session = Depends(get_session)):
    article = service.get_article(session, article_id)
    if not article:
        raise HTTPException(404, NOT_FOUND)
    return article
