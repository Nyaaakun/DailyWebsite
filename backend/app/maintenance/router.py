import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.auth.deps import require_admin
from app.auth.models import User
from app.config import settings
from app.db import get_session
from app.maintenance import service
from app.inputs import InputModel

router = APIRouter(tags=["maintenance"])


class MaintenanceOut(BaseModel):
    on: bool
    reason: str
    since: str | None


class MaintenanceIn(InputModel):
    on: bool
    reason: str = Field(default="", max_length=500)


def _out(s: service.State) -> MaintenanceOut:
    return MaintenanceOut(on=s.on, reason=s.reason, since=s.since)


@router.get("/api/maintenance", response_model=MaintenanceOut)
def get_status(session: Session = Depends(get_session)):
    return _out(service.read(session))


class LockIn(InputModel):
    reason: str = Field(default="", max_length=500)


@router.post("/api/maintenance/lock", response_model=MaintenanceOut)
def lock(
    request: Request,
    body: LockIn | None = None,
    x_maintenance_key: str | None = Header(default=None),
    session: Session = Depends(get_session),
):
    """Emergency stop with MAINTENANCE_KEY. Can only turn maintenance ON."""
    key = settings.maintenance_key
    if not key:
        raise HTTPException(503, "MAINTENANCE_KEY is not configured on the server")
    if not x_maintenance_key or not secrets.compare_digest(x_maintenance_key.encode(), key.encode()):
        from app.monitor import bad_key

        bad_key(request, "維護金鑰")
        raise HTTPException(401, "Invalid maintenance key")
    state = service.read(session)
    if state.on:
        return _out(state)
    ip = request.headers.get("x-forwarded-for", request.client.host if request.client else "?").split(",")[0].strip()
    reason = body.reason if body else ""
    return _out(service.set_state(session, True, reason, by=f"MAINTENANCE_KEY（來源 IP {ip}）"))


@router.put("/api/admin/maintenance", response_model=MaintenanceOut)
def set_status(body: MaintenanceIn, user: User = Depends(require_admin), session: Session = Depends(get_session)):
    return _out(service.set_state(session, body.on, body.reason, by=f"管理頁（user {user.id}）"))
