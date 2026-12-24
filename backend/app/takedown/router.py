"""著作權與內容移除申請: a public form (no login) for rights holders.

Each request is stored and mailed to the site owner (ALERT_TO) as "DailyWebsiteAlert: [copyright] 著作權與內容移除申請：..."
(time and place are added by the alert mail itself).
Nothing is removed automatically; the owner reviews it and marks it done in the admin page.
Spam guards: a hidden field that people never fill, and limits per IP and per day.
"""
import re
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from sqlmodel import Session, delete, func, select

from app.auth.deps import require_admin
from app.auth.models import utcnow
from app.alerts import service as alerts
from app.auth.requests import _clean
from app.config import settings
from app.db import get_session
from app.inputs import InputModel
from app.takedown.models import TakedownRequest


router = APIRouter(tags=["takedown"])

PER_IP_PER_HOUR = 3
PER_DAY = 20
KEEP_DAYS = 365  # closed requests are deleted after this

ROLES = {"owner": "權利人本人", "agent": "權利人的代理人", "other": "其他"}
KINDS = {"article": "文章內容", "image": "圖片", "synopsis": "簡介", "other": "其他"}
ACTIONS = {"remove": "移除", "edit": "修改內容", "credit": "補上或更正出處"}
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class TakedownIn(InputModel):
    role: Literal["owner", "agent", "other"]
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=200)
    locations: str = Field(min_length=1, max_length=2000)
    work: str = Field(min_length=1, max_length=2000)
    kind: Literal["article", "image", "synopsis", "other"]
    action: Literal["remove", "edit", "credit"]
    note: str = Field(default="", max_length=2000)
    confirm: bool
    website: str = Field(default="", max_length=200)  # hidden from people; bots fill it

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        v = v.strip()
        if not _EMAIL.match(v):
            raise ValueError("email 格式不正確")
        return v


class TakedownOut(BaseModel):
    id: int
    role: str
    name: str
    email: str
    locations: str
    work: str
    kind: str
    action: str
    note: str
    status: str
    created_at: datetime
    handled_at: datetime | None
    resolution: str = ""


def _ip(request: Request) -> str:
    return request.headers.get("x-forwarded-for", request.client.host if request.client else "").split(",")[0].strip()[:60]


@router.post("/api/takedown", status_code=204)
def submit(body: TakedownIn, request: Request, session: Session = Depends(get_session)):
    if body.website:
        return  # a bot: look successful, keep nothing
    if not body.confirm:
        raise HTTPException(422, "請勾選確認聲明")
    for field in ("name", "locations", "work"):
        if not getattr(body, field).strip():
            raise HTTPException(422, "請填寫所有必填欄位")

    ip = _ip(request)
    now = utcnow()
    count = lambda *where: session.exec(select(func.count()).select_from(TakedownRequest).where(*where)).one()  # noqa: E731
    if count(TakedownRequest.ip == ip, TakedownRequest.created_at >= now - timedelta(hours=1)) >= PER_IP_PER_HOUR:
        raise HTTPException(429, "送出次數太多，請一小時後再試")
    if count(TakedownRequest.created_at >= now - timedelta(days=1)) >= PER_DAY:
        raise HTTPException(429, "今天的申請已達上限，請明天再試")

    row = TakedownRequest(
        role=body.role, name=body.name.strip(), email=body.email, locations=body.locations.strip(),
        work=body.work.strip(), kind=body.kind, action=body.action, note=body.note.strip(), ip=ip,
    )
    session.add(row)
    session.commit()

    admin_url = f"{settings.public_url}/admin" if settings.public_url else "網站的管理頁"
    alerts.report(
        "copyright",
        f"著作權與內容移除申請：{_clean(row.name, 40)}",
        detail="\n".join([
            "網站不會自動移除任何內容，請確認後再處理。",
            "",
            f"身分：{ROLES[row.role]}",
            f"姓名或公司：{row.name}",
            f"聯絡 email：{row.email}",
            f"問題類型：{KINDS[row.kind]}",
            f"希望的處理方式：{ACTIONS[row.action]}",
            "",
            "本站的內容位置：",
            row.locations,
            "",
            "對方的原作品：",
            row.work,
            *(["", "補充說明：", row.note] if row.note else []),
            "",
            "────────",
            f"來源 IP：{ip}",
            f"處理完到管理頁標記：{admin_url}",
        ]),
        throttle=False,
        auto_maintenance=False,
    )


@router.get("/api/admin/takedown", response_model=list[TakedownOut], dependencies=[Depends(require_admin)])
def listing(session: Session = Depends(get_session)):
    return session.exec(select(TakedownRequest).order_by(TakedownRequest.status.desc(), TakedownRequest.created_at.desc())).all()


@router.get("/api/admin/pending-count", dependencies=[Depends(require_admin)])
def pending_count(session: Session = Depends(get_session)):
    """Things waiting for the admin, for the badge on the admin button: removal requests and access requests."""
    from app.auth.models import AccessRequest

    takedown = session.exec(select(func.count()).select_from(TakedownRequest).where(TakedownRequest.status == "pending")).one()
    access = session.exec(select(func.count()).select_from(AccessRequest).where(AccessRequest.status == "pending")).one()
    return {"takedown": takedown, "access": access}


class DoneIn(InputModel):
    resolution: str = Field(default="", max_length=2000)


@router.post("/api/admin/takedown/{request_id}/done", response_model=list[TakedownOut], dependencies=[Depends(require_admin)])
def mark_done(request_id: int, body: DoneIn | None = None, session: Session = Depends(get_session)):
    row = session.get(TakedownRequest, request_id)
    if not row:
        raise HTTPException(404, "找不到這筆申請")
    row.status, row.handled_at = "done", utcnow()
    row.resolution = (body.resolution.strip() if body else "")
    session.commit()
    return listing(session)


def cleanup(session: Session) -> int:
    """Delete requests closed more than KEEP_DAYS ago (run by the daily check)."""
    cutoff = utcnow() - timedelta(days=KEEP_DAYS)
    result = session.exec(delete(TakedownRequest).where(TakedownRequest.status == "done", TakedownRequest.handled_at < cutoff))
    session.commit()
    return result.rowcount or 0
