from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from app.auth.deps import current_user
from app.auth.models import User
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
def schedule(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return service.get_schedule(session, user.id)


@router.get("/search", response_model=list[AnimeSearchOut])
def search(
    q: str = Query("", max_length=100),
    limit: int = Query(20, ge=1, le=50),
    user: User = Depends(current_user),
    session: Session = Depends(get_session),
):
    return service.search(session, user.id, q, limit)


@router.get("/tracked", response_model=TrackedOut)
def tracked(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return service.tracked(session, user.id)


@router.get("/all", response_model=TrackedOut)
def all_anime(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return service.all_by_season(session, user.id)


@router.get("/{anime_id}", response_model=AnimeDetailOut)
def detail(anime_id: int, user: User = Depends(current_user), session: Session = Depends(get_session)):
    anime = session.get(Anime, anime_id)
    if not anime:
        raise HTTPException(404, "Anime not found")
    return service.to_detail(
        anime, service.get_state(session, user.id, anime.id), service.rating_stats(session, anime.id)
    )


@router.patch("/{anime_id}/track", response_model=AnimeDetailOut)
def track(
    anime_id: int, body: TrackIn, user: User = Depends(current_user), session: Session = Depends(get_session)
):
    anime = session.get(Anime, anime_id)
    if not anime:
        raise HTTPException(404, "Anime not found")
    state = service.update_state(session, user.id, anime, is_tracked=body.is_tracked)
    return service.to_detail(anime, state, service.rating_stats(session, anime.id))


@router.put("/{anime_id}/rating", response_model=AnimeDetailOut)
def rate(
    anime_id: int, body: RatingIn, user: User = Depends(current_user), session: Session = Depends(get_session)
):
    anime = session.get(Anime, anime_id)
    if not anime:
        raise HTTPException(404, "Anime not found")
    state = service.update_state(session, user.id, anime, rating=body.rating)
    return service.to_detail(anime, state, service.rating_stats(session, anime.id))
