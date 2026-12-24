import random
from datetime import date as Date

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from app.auth.deps import current_user
from app.auth.models import User
from app.db import get_session
from app.modules.acg import service as acg_service
from app.modules.anime import service as anime_service
from app.modules.news import service as news_service
from app.tz import today_tw

router = APIRouter(prefix="/api/digest", tags=["digest"])


class Slide(BaseModel):
    feature: str
    date: Date
    heading: str
    lines: list[str]
    line_links: list[str] = []
    image_url: str | None
    image_link: str | None = None
    images: list[dict] = []  # ACG: picture candidates in random order ({url, link}); the page skips ones that fail
    line_images: list[str | None] = []
    line_notes: list[str] = []
    link: str


def _acg_link(item) -> str:
    """Official site, else the first source; empty if neither."""
    return item.url or next((s.get("url") for s in item.sources or [] if s.get("url")), "") or ""


class DigestOut(BaseModel):
    slides: list[Slide]


@router.get("/today", response_model=DigestOut)
def today(user: User = Depends(current_user), session: Session = Depends(get_session)):
    slides: list[Slide] = []

    day = news_service.latest_day(session)
    if day:
        for key, label in (("international", "國際新聞"), ("tech", "科技新聞")):
            articles = getattr(day, key)
            if not articles:
                continue
            slides.append(
                Slide(
                    feature="news",
                    date=day.date,
                    heading=f"{label} · {len(articles)} 則",
                    lines=[a.title for a in articles],
                    line_links=[f"/news/{a.id}" for a in articles],
                    image_url=next((a.image_url for a in articles if a.image_url), None),
                    link="/news",
                )
            )

    latest, updated = anime_service.latest_updates(session, user.id)
    if latest:
        slides.append(
            Slide(
                feature="anime",
                date=latest,
                heading=f"動畫更新 · {len(updated)} 部",
                lines=[a.title for a in updated[:6]],
                # Opens the detail card right on the home page.
                line_links=[f"/?id={a.id}" for a in updated[:6]],
                line_images=[a.image_url for a in updated[:6]],
                line_notes=[a.latest_episode for a in updated[:6]],
                image_url=None,
                link="/anime",
            )
        )

    week = acg_service.this_week(session, user.id)
    if week:
        # A random item of this week that has a picture (a fresh pick on every visit).
        pictured = [i for i in week if i.image_url]
        random.shuffle(pictured)
        images = [{"url": i.image_url, "link": _acg_link(i) or None} for i in pictured[:5]]
        slides.append(
            Slide(
                feature="acg",
                date=today_tw(),
                heading=f"本週 ACG · {len(week)} 項",
                lines=[f"{acg_service.KIND_LABELS.get(i.kind, '')}｜{i.title}" for i in week[:5]],
                line_links=[_acg_link(i) for i in week[:5]],
                image_url=images[0]["url"] if images else None,
                image_link=images[0]["link"] if images else None,
                images=images,
                link="/acg",
            )
        )

    return DigestOut(slides=slides)
