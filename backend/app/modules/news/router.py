from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.auth.deps import current_user
from app.db import get_session
from app.modules.news import service
from app.modules.news.schemas import ArticleOut, NewsPageOut

router = APIRouter(prefix="/api/news", tags=["news"], dependencies=[Depends(current_user)])


@router.get("", response_model=NewsPageOut)
def list_news(
    page: int = Query(1, ge=1),
    days_per_page: int = Query(7, ge=1, le=31),
    session: Session = Depends(get_session),
):
    return service.list_days(session, page, days_per_page)


@router.get("/{article_id}", response_model=ArticleOut)
def get_news(article_id: int, session: Session = Depends(get_session)):
    article = service.get_article(session, article_id)
    if not article:
        raise HTTPException(404, "Article not found")
    return article
