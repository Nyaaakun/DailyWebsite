import secrets

from fastapi import APIRouter, Body, Depends, Header, HTTPException
from sqlmodel import Session, select

from app.config import settings
from app.db import get_session
from app.ingest.models import IngestLog
from app.ingest.service import IngestError, ingest_payload
from app.notify.service import safe_run

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


def check_key(x_api_key: str | None = Header(default=None)):
    if not settings.ingest_api_key:
        if settings.require_ingest_key:
            raise HTTPException(503, "INGEST_API_KEY is not configured on the server")
        return
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), settings.ingest_api_key.encode()):
        raise HTTPException(401, "Invalid API key")


@router.post("", dependencies=[Depends(check_key)])
def ingest(data: dict = Body(...), x_ingest_source: str | None = Header(default=None)):
    source = f"api:{x_ingest_source[:100]}" if x_ingest_source else "api"
    try:
        entry = ingest_payload(data, source)
    except IngestError as e:
        raise HTTPException(422, str(e))
    return {"status": "ok", "type": entry.type, "count": entry.count, "notify": safe_run()}


@router.get("/logs", response_model=list[IngestLog], dependencies=[Depends(check_key)])
def logs(limit: int = 50, session: Session = Depends(get_session)):
    return session.exec(select(IngestLog).order_by(IngestLog.id.desc()).limit(limit)).all()
