import re
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, field_validator
from sqlmodel import Session, delete, select

from app.auth.deps import require_admin
from app.auth import requests as access_requests
from app.auth.models import AccessRequest, AllowedEmail, User, UserSession
from app.db import get_session
from app.notify.models import KINDS, Subscription
from app.inputs import InputModel

router = APIRouter(prefix="/api/admin", tags=["admin"])

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AllowedEmailOut(BaseModel):
    email: str
    source: str
    added_by: str
    created_at: datetime | None
    name: str | None
    last_login_at: datetime | None
    subscriptions: list[str] = []


class AllowedEmailIn(InputModel):
    email: str

    @field_validator("email")
    @classmethod
    def _valid(cls, v: str) -> str:
        v = v.strip().lower()
        if len(v) > 254 or not EMAIL_RE.match(v):
            raise ValueError("Email 格式不正確")
        return v


def _list(session: Session) -> list[AllowedEmailOut]:
    users = {u.email: u for u in session.exec(select(User)).all()}
    admins = [u for u in users.values() if u.is_admin]
    rows = [AllowedEmailOut(email=u.email, source="admin", added_by="", created_at=None,
                            name=None, last_login_at=None) for u in sorted(admins, key=lambda u: u.id)]
    admin_emails = {u.email for u in admins}
    for a in session.exec(select(AllowedEmail).order_by(AllowedEmail.created_at)).all():
        if a.email not in admin_emails:
            rows.append(AllowedEmailOut(email=a.email, source="list", added_by=a.added_by,
                                        created_at=a.created_at, name=None, last_login_at=None))
    subs: dict[int, set[str]] = {}
    for s in session.exec(select(Subscription)).all():
        subs.setdefault(s.user_id, set()).add(s.kind)
    for r in rows:
        if u := users.get(r.email):
            r.name, r.last_login_at = u.name, u.last_login_at
            r.subscriptions = [k for k in KINDS if k in subs.get(u.id, set())]
    return rows


def _is_admin_email(session: Session, email: str) -> bool:
    return session.exec(select(User.id).where(User.email == email, User.is_admin == True)).first() is not None  # noqa: E712


@router.get("/allowed-emails", response_model=list[AllowedEmailOut])
def list_allowed(_: User = Depends(require_admin), session: Session = Depends(get_session)):
    return _list(session)


@router.post("/allowed-emails", response_model=list[AllowedEmailOut], status_code=201)
def add_allowed(body: AllowedEmailIn, admin: User = Depends(require_admin), session: Session = Depends(get_session)):
    if _is_admin_email(session, body.email) or session.get(AllowedEmail, body.email):
        raise HTTPException(409, "這個 email 已經在名單裡")
    session.add(AllowedEmail(email=body.email, added_by=admin.email))
    access_requests.forget(session, body.email)
    session.commit()
    return _list(session)


@router.delete("/allowed-emails/{email}", response_model=list[AllowedEmailOut])
def remove_allowed(email: str, _: User = Depends(require_admin), session: Session = Depends(get_session)):
    email = email.strip().lower()
    if _is_admin_email(session, email):
        raise HTTPException(400, "管理者不能從名單移除")
    row = session.get(AllowedEmail, email)
    if not row:
        raise HTTPException(404, "名單裡沒有這個 email")
    session.delete(row)
    user = session.exec(select(User).where(User.email == email)).first()
    if user:
        session.exec(delete(UserSession).where(UserSession.user_id == user.id))
    session.commit()
    return _list(session)


class AccessRequestOut(BaseModel):
    email: str
    name: str
    picture: str | None
    attempts: int
    created_at: datetime
    last_attempt_at: datetime


def _request(session: Session, email: str) -> AccessRequest:
    row = session.get(AccessRequest, email.strip().lower())
    if not row or row.status != "pending":
        raise HTTPException(404, "找不到這筆申請，可能已經處理過了")
    return row


@router.get("/access-requests", response_model=list[AccessRequestOut])
def list_requests(_: User = Depends(require_admin), session: Session = Depends(get_session)):
    return access_requests.pending(session)


class ApproveOut(BaseModel):
    mailed: bool
    requests: list[AccessRequestOut]
    allowed: list[AllowedEmailOut]


@router.post("/access-requests/{email}/approve", response_model=ApproveOut)
def approve_request(email: str, admin: User = Depends(require_admin), session: Session = Depends(get_session)):
    mailed = access_requests.approve(session, _request(session, email), admin.email)
    return {"mailed": mailed, "requests": access_requests.pending(session), "allowed": _list(session)}


@router.post("/access-requests/{email}/reject", response_model=list[AccessRequestOut])
def reject_request(email: str, _: User = Depends(require_admin), session: Session = Depends(get_session)):
    access_requests.reject(session, _request(session, email))
    return access_requests.pending(session)
