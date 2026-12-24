import logging

from pydantic import ValidationError
from sqlmodel import Session

from app import safebrowsing
from app.blocklist import service as blocklist
from app.db import engine
from app.ingest.models import IngestLog
from app.modules.acg.schemas import AcgIngest
from app.modules.acg.service import ingest_acg
from app.modules.anime.schemas import AnimeInfoIngest, AnimeIngest
from app.modules.anime.service import ingest_anime, ingest_anime_info
from app.modules.news.schemas import NewsIngest
from app.modules.news.service import ingest_news

log = logging.getLogger("ingest")

HANDLERS = {
    "news": (NewsIngest, ingest_news),
    "anime": (AnimeIngest, ingest_anime),
    "anime_info": (AnimeInfoIngest, ingest_anime_info),
    "acg": (AcgIngest, ingest_acg),
}


class IngestError(Exception):
    pass


def ingest_payload(data: dict, source: str) -> IngestLog:
    kind = data.get("type") if isinstance(data, dict) else None
    entry = IngestLog(type=str(kind), source=source, status="error")
    if isinstance(data, dict):
        entry.date = str(data["date"]) if data.get("date") else None
    try:
        if kind not in HANDLERS:
            raise IngestError(f'Unknown "type": {kind!r}. Expected one of {list(HANDLERS)}')
        schema, handler = HANDLERS[kind]
        try:
            payload = schema.model_validate(data)
        except ValidationError as e:
            raise IngestError(e.json(include_url=False)) from e
        safebrowsing.scrub_payload(payload, kind)
        with Session(engine) as session:
            blocklist.apply(session, payload, kind)  # content the admin removed stays out
            entry.count = handler(session, payload)
        entry.status = "ok"
        return entry
    except IngestError as e:
        entry.message = str(e)
        raise
    finally:
        with Session(engine) as session:
            session.add(entry)
            session.commit()
            session.refresh(entry)

