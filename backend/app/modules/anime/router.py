from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.db import get_session
from app.modules.anime import service
from app.modules.anime.models import Anime
from app.modules.anime.schemas import (
    AnimeDetailOut,
    AnimeSearchOut,
    RatingIn,
    ScheduleOut,
    TrackedOut,
    TrackIn,
)

router = APIRouter(prefix="/api/anime", tags=["anime"])


@router.get("/schedule", response_model=ScheduleOut)
def schedule(session: Session = Depends(get_session)):
    return service.get_schedule(session)


@router.get("/search", response_model=list[AnimeSearchOut])
def search(
    q: str = Query("", max_length=100),
    limit: int = Query(20, ge=1, le=50),
    session: Session = Depends(get_session),
):
    return service.search(session, q, limit)


@router.get("/tracked", response_model=TrackedOut)
def tracked(session: Session = Depends(get_session)):
    return service.tracked(session)


@router.get("/{anime_id}", response_model=AnimeDetailOut)
def detail(anime_id: int, session: Session = Depends(get_session)):
    anime = session.get(Anime, anime_id)
    if not anime:
        raise HTTPException(404, "Anime not found")
    return service.to_detail(anime)


@router.patch("/{anime_id}/track", response_model=AnimeDetailOut)
def track(anime_id: int, body: TrackIn, session: Session = Depends(get_session)):
    anime = session.get(Anime, anime_id)
    if not anime:
        raise HTTPException(404, "Anime not found")
    anime.is_tracked = body.is_tracked
    session.commit()
    session.refresh(anime)
    return service.to_detail(anime)


@router.put("/{anime_id}/rating", response_model=AnimeDetailOut)
def rate(anime_id: int, body: RatingIn, session: Session = Depends(get_session)):
    anime = session.get(Anime, anime_id)
    if not anime:
        raise HTTPException(404, "Anime not found")
    anime.rating = body.rating
    session.commit()
    session.refresh(anime)
    return service.to_detail(anime)
