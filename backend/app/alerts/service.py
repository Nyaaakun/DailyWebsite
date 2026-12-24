"""Report problems to the site owner by creating a Gmail draft via the Apps Script.

Usage:
    from app.alerts import service as alerts
    alerts.report("error", "新聞匯入失敗", detail="...")

Inside an `except` block the traceback is attached automatically.
A critical alert also switches the site into maintenance mode (auto_maintenance=False to skip).
Drafts go to the Gmail account that owns the Apps Script, so no address is stored here.
report() never raises.
"""
import hashlib
import logging
import os
import socket
import sys
import threading
import traceback
from datetime import datetime, timedelta

from sqlmodel import Session

from app.auth.models import as_utc, utcnow
from app.config import ON_VERCEL
from app.notify import mailer
from app.tz import TAIPEI

log = logging.getLogger("alerts")

LEVELS = ("critical", "error", "warning", "copyright")  # copyright: a takedown request from the public form
# The same alert is mailed at most once per cooldown; repeats in between are counted.
COOLDOWN = {
    "critical": timedelta(minutes=15),
    "error": timedelta(hours=1),
    "warning": timedelta(hours=24),
    "copyright": timedelta(0),  # every request is mailed
}
SUBJECT_MAX = 120

_memory: dict[str, datetime] = {}  # fallback throttle when the DB is unreachable
_lock = threading.Lock()


def _key(level: str, content: str) -> str:
    return hashlib.sha256(f"{level}\n{content}".encode()).hexdigest()[:32]


def _where() -> str:
    if ON_VERCEL:
        return f"Vercel（{os.environ.get('VERCEL_REGION', '?')}）"
    return f"本機（{socket.gethostname()}）"


def _throttle(level: str, content: str, now: datetime) -> tuple[bool, int, int]:
    """Return (should_send, total occurrences, repeats suppressed since last mail)."""
    key = _key(level, content)
    try:
        from app.alerts.models import AlertLog
        from app.db import engine

        with Session(engine) as session:
            row = session.get(AlertLog, key)
            if row is None:
                row = AlertLog(key=key, level=level, content=content, first_at=now, last_at=now)
                session.add(row)
            else:
                row.total += 1
                row.last_at = now
            last = as_utc(row.last_sent_at) if row.last_sent_at else None
            send = last is None or now - last >= COOLDOWN[level]
            suppressed = row.suppressed
            if send:
                row.last_sent_at = now
                row.suppressed = 0
            else:
                row.suppressed += 1
            total = row.total
            session.commit()
            return send, total, suppressed
    except Exception:
        log.warning("Alert throttle DB unavailable, using in-memory throttle", exc_info=True)
        with _lock:
            last = _memory.get(key)
            send = last is None or now - last >= COOLDOWN[level]
            if send:
                _memory[key] = now
        return send, 0, 0


USER_REASON = "系統偵測到異常，暫停服務中。"


def _auto_lock(content: str) -> str:
    try:
        from app.db import engine
        from app.maintenance import service as maintenance

        with Session(engine) as session:
            if maintenance.read(session).on:
                return "維護模式原本就已開啟"
            maintenance.set_state(session, True, USER_REASON, by=f"critical 警報自動觸發：{content}", notify=False)
        return "已自動進入維護模式，確認沒問題後請到管理頁解除"
    except Exception:
        log.exception("Auto maintenance failed")
        return "自動進入維護模式失敗（資料庫無法寫入），請手動處理"


def _body(level: str, content: str, detail: str, now: datetime, total: int, suppressed: int, action: str) -> str:
    lines = [
        f"等級：{level}",
        f"時間：{now.astimezone(TAIPEI):%Y-%m-%d %H:%M:%S}（台灣時間）",
        f"位置：{_where()}",
        f"內容：{content}",
    ]
    if action:
        lines.append(f"維護模式：{action}")
    if total > 1:
        lines.append(f"累計發生：{total} 次")
    if suppressed:
        lines.append(f"上一封警報之後又發生 {suppressed} 次（冷卻期間不重複寄信）")
    if detail:
        lines += ["", "詳細資訊：", detail.rstrip()]
    return "\n".join(lines)


def report(
    level: str, content: str, detail: str | None = None, throttle: bool = True, auto_maintenance: bool = True
) -> bool:
    """Create an alert draft. Returns True if a draft was created."""
    try:
        if level not in LEVELS:
            content = f"（未知等級 {level}）{content}"
            level = "error"
        content = " ".join(str(content).split())[:SUBJECT_MAX] or "（無內容）"
        if detail is None:
            exc = sys.exc_info()[1]
            detail = "".join(traceback.format_exception(exc)) if exc else ""
        log.log(logging.CRITICAL if level == "critical" else logging.ERROR if level == "error" else logging.WARNING,
                "ALERT [%s] %s", level, content)

        # Lock first: stopping the site must not depend on the mail going through.
        action = _auto_lock(content) if level == "critical" and auto_maintenance else ""

        if not mailer.is_configured():
            log.warning("Alert not mailed: APPS_SCRIPT_URL / APPS_SCRIPT_SECRET not set")
            return False

        now = utcnow()
        send, total, suppressed = _throttle(level, content, now) if throttle else (True, 0, 0)
        if not send:
            return False

        msg = {
            "subject": f"DailyWebsiteAlert: [{level}] {content}",
            "text": _body(level, content, detail, now, total, suppressed, action),
        }
        ok = mailer.send_batch([msg], timeout=20)[0]
        if not ok:
            log.error("Alert draft was rejected by Apps Script")
        return ok
    except Exception:
        log.exception("Failed to report alert [%s] %s", level, content)
        return False


def critical(content: str, detail: str | None = None, auto_maintenance: bool = True) -> bool:
    return report("critical", content, detail, auto_maintenance=auto_maintenance)


def error(content: str, detail: str | None = None) -> bool:
    return report("error", content, detail)


def warning(content: str, detail: str | None = None) -> bool:
    return report("warning", content, detail)
