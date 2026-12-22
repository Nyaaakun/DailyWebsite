from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from app.auth.deps import current_user
from app.auth.models import User
from app.db import get_session
from app.ingest.router import check_key
from app.notify import service
from app.notify.models import KINDS, Subscription
from app.inputs import InputModel

router = APIRouter(prefix="/api", tags=["notify"])


class SubscriptionsOut(BaseModel):
    news: bool
    anime: bool
    acg: bool


class SubscribeIn(InputModel):
    subscribed: bool


def _state(session: Session, user: User) -> SubscriptionsOut:
    kinds = set(session.exec(select(Subscription.kind).where(Subscription.user_id == user.id)).all())
    return SubscriptionsOut(news="news" in kinds, anime="anime" in kinds, acg="acg" in kinds)


@router.get("/subscriptions", response_model=SubscriptionsOut)
def subscriptions(user: User = Depends(current_user), session: Session = Depends(get_session)):
    return _state(session, user)


@router.put("/subscriptions/{kind}", response_model=SubscriptionsOut)
def subscribe(
    kind: str, body: SubscribeIn, user: User = Depends(current_user), session: Session = Depends(get_session)
):
    if kind not in KINDS:
        raise HTTPException(404, "Unknown subscription")
    row = session.get(Subscription, (user.id, kind))
    if body.subscribed and not row:
        session.add(Subscription(user_id=user.id, kind=kind))
    elif not body.subscribed and row:
        session.delete(row)
    session.commit()
    return _state(session, user)


@router.post("/notify/run", dependencies=[Depends(check_key)])
def run_notifications(session: Session = Depends(get_session)):
    return service.run(session)
