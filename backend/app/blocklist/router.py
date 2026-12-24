"""Admin-only removal of content (e.g. after a copyright request); each removal is added to the block list."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete
from sqlmodel import Session, select

from app.auth.deps import require_admin
from app.blocklist.models import BlockedContent
from app.blocklist.service import block
from app.db import get_session

router = APIRouter(prefix="/api/admin", tags=["blocklist"], dependencies=[Depends(require_admin)])


class BlockedOut(BaseModel):
    id: int
    kind: str
    value: str
    label: str
    created_at: datetime


@router.get("/blocked", response_model=list[BlockedOut])
def listing(session: Session = Depends(get_session)):
    return session.exec(select(BlockedContent).order_by(BlockedContent.created_at.desc())).all()


@router.delete("/blocked/{row_id}", response_model=list[BlockedOut])
def unblock(row_id: int, session: Session = Depends(get_session)):
    row = session.get(BlockedContent, row_id)
    if row:
        session.delete(row)
        session.commit()
    return listing(session)


@router.delete("/news/{article_id}", status_code=204)
def delete_news(article_id: int, session: Session = Depends(get_session)):
    from app.modules.news.models import NewsArticle

    a = session.get(NewsArticle, article_id)
    if not a:
        raise HTTPException(404, "找不到這篇新聞")
    for s in a.sources:
        block(session, "news_source", s.url, f"{a.date} {a.title}")
    block(session, "image", a.image_url, f"新聞：{a.title}")
    session.delete(a)  # sources go with it (cascade)
    session.commit()


@router.post("/anime/{anime_id}/clear-image", status_code=204)
def clear_anime_image(anime_id: int, session: Session = Depends(get_session)):
    from app.modules.anime.models import Anime

    a = session.get(Anime, anime_id)
    if not a:
        raise HTTPException(404, "找不到這部動畫")
    block(session, "image", a.image_url, f"動畫：{a.title}")
    a.image_url = None
    session.commit()


@router.post("/anime/{anime_id}/clear-synopsis", status_code=204)
def clear_anime_synopsis(anime_id: int, session: Session = Depends(get_session)):
    from app.modules.anime.models import Anime

    a = session.get(Anime, anime_id)
    if not a:
        raise HTTPException(404, "找不到這部動畫")
    block(session, "synopsis", a.title, f"動畫：{a.title}")
    a.synopsis = ""
    session.commit()


@router.delete("/acg/{item_id}", status_code=204)
def delete_acg(item_id: int, session: Session = Depends(get_session)):
    from app.modules.acg.models import AcgItem, AcgTrack

    item = session.get(AcgItem, item_id)
    if not item:
        raise HTTPException(404, "找不到這個項目")
    block(session, "acg", item.key, f"ACG：{item.title}")
    block(session, "image", item.image_url, f"ACG：{item.title}")
    session.exec(delete(AcgTrack).where(AcgTrack.item_id == item.id))
    session.delete(item)
    session.commit()


@router.post("/acg/{item_id}/clear-image", status_code=204)
def clear_acg_image(item_id: int, session: Session = Depends(get_session)):
    from app.modules.acg.models import AcgItem

    item = session.get(AcgItem, item_id)
    if not item:
        raise HTTPException(404, "找不到這個項目")
    block(session, "image", item.image_url, f"ACG：{item.title}")
    item.image_url = None
    session.commit()
