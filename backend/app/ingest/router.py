import secrets

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request
from sqlmodel import Session, select

from app.alerts import service as alerts
from app.config import settings
from app.db import get_session
from app.ingest.models import IngestLog
from app.ingest.service import IngestError, ingest_payload
from app.notify.service import safe_run

router = APIRouter(prefix="/api/ingest", tags=["ingest"])


def check_key(request: Request, x_api_key: str | None = Header(default=None)):
    if not settings.ingest_api_key:
        if settings.require_ingest_key:
            raise HTTPException(503, "INGEST_API_KEY is not configured on the server")
        return
    if not x_api_key or not secrets.compare_digest(x_api_key.encode(), settings.ingest_api_key.encode()):
        from app.monitor import bad_key

        bad_key(request, "API 金鑰")
        raise HTTPException(401, "Invalid API key")


@router.post("", dependencies=[Depends(check_key)])
def ingest(data: dict = Body(...), x_ingest_source: str | None = Header(default=None)):
    source = f"api:{x_ingest_source[:100]}" if x_ingest_source else "api"
    try:
        entry = ingest_payload(data, source)
    except IngestError as e:
        alerts.error("匯入資料格式錯誤", f"來源：{source}\n\n{str(e)[:4000]}")
        raise HTTPException(422, str(e))
    return {"status": "ok", "type": entry.type, "count": entry.count, "notify": safe_run()}


@router.get("/acg-items", dependencies=[Depends(check_key)])
def acg_items(session: Session = Depends(get_session)):
    from app.modules.acg.service import known

    return {"items": known(session)}


@router.get("/anime-items", dependencies=[Depends(check_key)])
def anime_items(session: Session = Depends(get_session)):
    from app.modules.anime.service import known

    return {"items": known(session)}


@router.get("/logs", response_model=list[IngestLog], dependencies=[Depends(check_key)])
def logs(limit: int = 50, session: Session = Depends(get_session)):
    return session.exec(select(IngestLog).order_by(IngestLog.id.desc()).limit(limit)).all()


@router.post("/scan-links", dependencies=[Depends(check_key)])
def scan_links(remove: bool = False, session: Session = Depends(get_session)):
    """Check every stored link with Google Safe Browsing. Reports only, unless remove=true."""
    from app import safebrowsing

    try:
        return safebrowsing.scan_database(session, remove=remove)
    except safebrowsing.Unavailable as e:
        raise HTTPException(502, f"Safe Browsing unavailable: {e}") from None
