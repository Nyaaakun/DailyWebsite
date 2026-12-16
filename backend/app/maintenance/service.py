"""Maintenance mode: an emergency switch stored in the DB.

When on, every /api request except login and the switch itself gets 503
(admins are let through), and the local inbox importer stops importing.
The flag is cached per server instance for CACHE_SECONDS.
"""
import json
import logging
import threading
import time
from dataclasses import dataclass

from sqlmodel import Session

from app.auth.models import as_utc, utcnow
from app.maintenance.models import SiteSetting

log = logging.getLogger("maintenance")

KEY = "maintenance"
CACHE_SECONDS = 5


@dataclass(frozen=True)
class State:
    on: bool = False
    reason: str = ""
    since: str | None = None
    by: str = ""


_cache: tuple[float, State] | None = None
_lock = threading.Lock()


def read(session: Session) -> State:
    row = session.get(SiteSetting, KEY)
    if not row or not row.value:
        return State()
    data = json.loads(row.value)
    return State(
        on=bool(data.get("on")),
        reason=data.get("reason", ""),
        since=as_utc(row.updated_at).isoformat() if data.get("on") else None,
        by=row.updated_by,
    )


def current() -> State:
    """Cached state. Fails open: if the DB can't be read, the site is not blocked."""
    global _cache
    now = time.monotonic()
    with _lock:
        if _cache and _cache[0] > now:
            return _cache[1]
    try:
        from app.db import engine

        with Session(engine) as session:
            state = read(session)
    except Exception:
        log.warning("Could not read maintenance flag; treating as off", exc_info=True)
        state = State()
    with _lock:
        _cache = (now + CACHE_SECONDS, state)
    return state


def set_state(session: Session, on: bool, reason: str = "", by: str = "", notify: bool = True) -> State:
    global _cache
    row = session.get(SiteSetting, KEY) or SiteSetting(key=KEY)
    row.value = json.dumps({"on": on, "reason": reason.strip()[:200] if on else ""}, ensure_ascii=False)
    row.updated_at = utcnow()
    row.updated_by = by
    session.add(row)
    session.commit()
    with _lock:
        _cache = None
    state = read(session)
    if not notify:
        return state

    from app.alerts import service as alerts

    if on:
        alerts.report(
            "critical", "網站已切換到維護模式",
            detail=f"操作者：{by or '未知'}\n原因：{state.reason or '（未填）'}",
            throttle=False, auto_maintenance=False,
        )
    else:
        alerts.report("warning", "網站已解除維護模式", detail=f"操作者：{by or '未知'}", throttle=False)
    return state
