from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.auth.deps import current_user
from app.auth.models import User
from app.db import get_session
from app.modules.acg import service
from app.modules.acg.models import AcgItem
from app.modules.acg.schemas import AcgItemOut, AcgListOut, TrackIn

router = APIRouter(prefix="/api/acg", tags=["acg"])


@router.get("", response_model=AcgListOut)
def listing(past: bool = False, user: User = Depends(current_user), session: Session = Depends(get_session)):
    return service.listing(session, user.id, past)


@router.put("/{item_id}/track", response_model=AcgItemOut)
def track(item_id: int, body: TrackIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    item = session.get(AcgItem, item_id)
    if not item:
        raise HTTPException(404, "找不到這個項目")
    return service.set_tracked(session, user.id, item, body.is_tracked)
