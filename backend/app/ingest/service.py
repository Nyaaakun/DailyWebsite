import json
import logging
import shutil
import threading
import time
from datetime import datetime
from pathlib import Path

from pydantic import ValidationError
from sqlmodel import Session

from app.config import settings
from app.db import engine
from app.ingest.models import IngestLog
from app.modules.anime.schemas import AnimeIngest
from app.modules.anime.service import ingest_anime
from app.modules.news.schemas import NewsIngest
from app.modules.news.service import ingest_news

log = logging.getLogger("ingest")

HANDLERS = {
    "news": (NewsIngest, ingest_news),
    "anime": (AnimeIngest, ingest_anime),
}


class IngestError(Exception):
    pass


def ingest_payload(data: dict, source: str) -> IngestLog:
    kind = data.get("type") if isinstance(data, dict) else None
    entry = IngestLog(type=str(kind), source=source, status="error")
    if isinstance(data, dict):
        entry.date = str(data.get("date"))
    try:
        if kind not in HANDLERS:
            raise IngestError(f'Unknown "type": {kind!r}. Expected one of {list(HANDLERS)}')
        schema, handler = HANDLERS[kind]
        try:
            payload = schema.model_validate(data)
        except ValidationError as e:
            raise IngestError(e.json(include_url=False)) from e
        with Session(engine) as session:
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


def _move(path: Path, folder: str) -> None:
    dest_dir = settings.inbox_dir / folder
    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    shutil.move(str(path), dest_dir / f"{stamp}_{path.name}")


def process_inbox() -> int:
    imported = 0
    settings.inbox_dir.mkdir(parents=True, exist_ok=True)
    for path in sorted(settings.inbox_dir.glob("*.json")):
        if time.time() - path.stat().st_mtime < 3:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            with Session(engine) as session:
                session.add(IngestLog(type="?", source=f"inbox:{path.name}", status="error",
                                      message=f"Invalid JSON: {e}"))
                session.commit()
            log.error("Invalid JSON in %s: %s", path.name, e)
            _move(path, "failed")
            continue
        try:
            entry = ingest_payload(data, f"inbox:{path.name}")
            log.info("Imported %s (%s, %d items)", path.name, entry.type, entry.count)
            _move(path, "processed")
            imported += 1
        except IngestError as e:
            log.error("Failed to import %s: %s", path.name, e)
            _move(path, "failed")
    return imported


def start_inbox_watcher(stop: threading.Event) -> threading.Thread:
    def loop():
        while not stop.is_set():
            try:
                process_inbox()
            except Exception:
                log.exception("Inbox watcher error")
            stop.wait(settings.inbox_poll_seconds)

    thread = threading.Thread(target=loop, name="inbox-watcher", daemon=True)
    thread.start()
    return thread
