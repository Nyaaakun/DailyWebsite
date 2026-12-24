"""Detect problems and turn them into alerts (see app.alerts.service for levels)."""
import logging
import secrets
import threading
import time
import traceback
from collections import Counter, deque
from datetime import datetime

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import exc as sa_exc
from sqlmodel import Session, func, select
from starlette.concurrency import run_in_threadpool

from app.alerts import service as alerts
from app.auth.models import as_utc
from app.config import settings
from app.db import get_session
from app.tz import TAIPEI, today_tw

log = logging.getLogger("monitor")


def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "?")


# ---- request flood (critical: can run up costs) ------------------------------------------

class _Window:
    """Fixed one-minute request window for this server instance."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.start = time.monotonic()
        self.count = 0
        self.ips: Counter[str] = Counter()
        self.paths: Counter[str] = Counter()
        self.reported = False

    def hit(self, ip: str, path: str) -> dict | None:
        with self.lock:
            now = time.monotonic()
            if now - self.start >= 60:
                self.start, self.count, self.reported = now, 0, False
                self.ips.clear()
                self.paths.clear()
            self.count += 1
            self.ips[ip] += 1
            self.paths[path] += 1
            if self.count > settings.flood_requests_per_minute and not self.reported:
                self.reported = True
                return {"count": self.count, "ips": self.ips.most_common(5), "paths": self.paths.most_common(5)}
        return None


_window = _Window()


async def flood_guard(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        burst = _window.hit(client_ip(request), request.url.path)
        if burst:
            detail = (
                f"這台伺服器在 1 分鐘內收到超過 {settings.flood_requests_per_minute} 個 API 請求。\n\n"
                "來源 IP 前 5 名：\n" + "\n".join(f"  {ip}：{n}" for ip, n in burst["ips"]) +
                "\n\n網址前 5 名：\n" + "\n".join(f"  {p}：{n}" for p, n in burst["paths"])
            )
            await run_in_threadpool(alerts.critical, "短時間內大量 API 請求", detail)
    return await call_next(request)


# ---- unhandled errors (error) and database outages (critical) -----------------------------

DB_ERRORS = (sa_exc.OperationalError, sa_exc.InterfaceError, sa_exc.TimeoutError)
DB_FAIL_THRESHOLD = 3
DB_FAIL_WINDOW = 300
_db_failures: deque[float] = deque()
_db_lock = threading.Lock()


def _db_outage() -> bool:
    """True once DB_FAIL_THRESHOLD connection failures happen within DB_FAIL_WINDOW seconds."""
    with _db_lock:
        now = time.monotonic()
        _db_failures.append(now)
        while _db_failures and now - _db_failures[0] > DB_FAIL_WINDOW:
            _db_failures.popleft()
        return len(_db_failures) >= DB_FAIL_THRESHOLD


def _report_exception(request: Request, exc: Exception) -> None:
    route = request.scope.get("route")
    where = getattr(route, "path", request.url.path)
    detail = f"{request.method} {request.url.path}\n\n" + "".join(traceback.format_exception(exc))
    if isinstance(exc, DB_ERRORS):
        if _db_outage():
            # Maintenance mode is stored in the same database, so it can't be switched on here.
            alerts.critical(
                "資料庫連線失敗",
                f"{DB_FAIL_WINDOW // 60} 分鐘內發生 {DB_FAIL_THRESHOLD} 次以上資料庫連線錯誤。\n"
                "資料庫無法使用，所以沒有自動進入維護模式。\n\n" + detail,
                auto_maintenance=False,
            )
        return
    alerts.error(f"API 錯誤：{type(exc).__name__} @ {where}", detail)


async def unhandled_error(request: Request, exc: Exception):
    log.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
    await run_in_threadpool(_report_exception, request, exc)
    return JSONResponse({"detail": "Internal Server Error"}, status_code=500)


# ---- rejected keys (error) ---------------------------------------------------------------

def bad_key(request: Request, label: str) -> None:
    alerts.error(
        f"{label}錯誤",
        f"有人用錯誤的金鑰呼叫 {request.method} {request.url.path}\n"
        f"來源 IP：{client_ip(request)}\nUser-Agent：{request.headers.get('user-agent', '?')}\n\n"
        "偶爾一次可能是本機 .env 和 Vercel 的金鑰不一致；短時間大量出現代表有人在嘗試猜金鑰。",
    )


# ---- endpoints ---------------------------------------------------------------------------

router = APIRouter(tags=["monitor"])


def _check_ingest_key(request: Request, x_api_key: str | None = Header(default=None)) -> None:
    key = settings.ingest_api_key
    if not key or not x_api_key or not secrets.compare_digest(x_api_key.encode(), key.encode()):
        bad_key(request, "API 金鑰")
        raise HTTPException(401, "Invalid API key")


@router.post("/api/alerts/report", dependencies=[Depends(_check_ingest_key)])
def report_from_client(
    level: str = Body(...), content: str = Body(..., max_length=300), detail: str = Body("", max_length=20000)
):
    """For the local inbox importer. Only error/warning, so this key can't trigger maintenance mode."""
    from app.inputs import clean_text, one_line

    if level not in ("error", "warning"):
        raise HTTPException(422, "level must be error or warning")
    return {"sent": alerts.report(level, f"本機匯入：{one_line(content)}", clean_text(detail))}


def _check_cron(request: Request, authorization: str | None = Header(default=None),
                x_api_key: str | None = Header(default=None)) -> None:
    """Vercel Cron sends `Authorization: Bearer <CRON_SECRET>`; the ingest key also works (manual runs)."""
    cron = settings.cron_secret
    if cron and authorization and secrets.compare_digest(authorization.encode(), f"Bearer {cron}".encode()):
        return
    key = settings.ingest_api_key
    if key and x_api_key and secrets.compare_digest(x_api_key.encode(), key.encode()):
        return
    bad_key(request, "排程檢查金鑰")
    raise HTTPException(401, "Unauthorized")


@router.get("/api/monitor/daily-check", dependencies=[Depends(_check_cron)])
def daily_check(session: Session = Depends(get_session)):
    """Run once a day (Vercel Cron): alert if today's news / anime files haven't been imported."""
    from app.ingest.models import IngestLog

    today = today_tw()
    midnight = datetime(today.year, today.month, today.day, tzinfo=TAIPEI)
    missing = {}
    for kind, label in (("news", "新聞"), ("anime", "動畫")):
        last = session.exec(
            select(func.max(IngestLog.received_at)).where(IngestLog.type == kind, IngestLog.status == "ok")
        ).one()
        if last is None or as_utc(last) < midnight:
            seen = f"{as_utc(last).astimezone(TAIPEI):%Y-%m-%d %H:%M}" if last else "從來沒有"
            missing[kind] = seen
            alerts.error(
                f"今天的{label}還沒匯入",
                f"檢查時間：{datetime.now(TAIPEI):%Y-%m-%d %H:%M}（台灣時間）\n上一次成功匯入{label}：{seen}\n\n"
                "可能原因：電腦沒開或在睡眠、Windows 排程停了、Claude Schedule 沒產生檔案、"
                "本機連不上網站或 INGEST_API_KEY 錯誤。請看 inbox\\import.log。",
            )
    # ACG reminders are date-based, not import-based: make sure they go out even on days without imports.
    from app.modules.acg.service import cleanup
    from app.notify import service as notify

    try:
        removed = cleanup(session)
    except Exception:
        alerts.error("清理過期 ACG 資料失敗")
        removed = 0

    from app.modules.news.service import cleanup as news_cleanup
    from app.takedown.router import cleanup as takedown_cleanup

    try:
        news_removed = news_cleanup(session)
    except Exception:
        alerts.error("清理一年前的新聞失敗")
        news_removed = 0

    try:
        takedown_removed = takedown_cleanup(session)
    except Exception:
        alerts.error("清理已處理的移除申請失敗")
        takedown_removed = 0

    return {"date": today.isoformat(), "missing": missing, "notify": notify.safe_run(), "acg_removed": removed,
            "takedown_removed": takedown_removed, "news_removed": news_removed}


def install(app) -> None:
    app.middleware("http")(flood_guard)
    app.add_exception_handler(Exception, unhandled_error)
    app.include_router(router)

