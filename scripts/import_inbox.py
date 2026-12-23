"""Upload JSON files in inbox/ to the website's POST /api/ingest.

Runs from the Windows scheduled task. Needs only PUBLIC_URL and INGEST_API_KEY in
backend/.env; it never connects to the database. The server validates and imports
each file and then prepares the subscriber emails.

  ok (200)            -> moved to inbox/processed/
  invalid file (422)  -> moved to inbox/failed/
  anything else       -> left in inbox/ and retried on the next run

It also keeps inbox/state/acg_items.json (the site's current ACG items, so Claude
Schedule can reuse their ids) and inbox/state/anime_items.json (every show with what
it is missing, for anime_info backfills) and deletes old files from processed/ and failed/.
"""
import json
import logging
import shutil
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import settings  # noqa: E402

log = logging.getLogger("import_inbox")

MAX_BYTES = 4 * 1024 * 1024  # Vercel rejects request bodies over 4.5 MB
MAX_NOTIFY_ATTEMPTS = 6
TIMEOUT = 120
STATE_MAX_AGE = 20 * 3600  # refresh acg_items.json at least this often
KEEP_DAYS = {"processed": 30, "failed": 90}


class Stop(Exception):
    """Problem that affects every file (config, network, maintenance): stop this run."""


def post(path: str, body: bytes | None = None, source: str = "", method: str = "POST") -> tuple[int, dict]:
    req = urllib.request.Request(
        f"{settings.public_url}{path}",
        data=body,
        method=method,
        headers={"X-API-Key": settings.ingest_api_key, "Content-Type": "application/json; charset=utf-8"},
    )
    if source:
        req.add_header("X-Ingest-Source", source.encode("ascii", "replace").decode())
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        raise Stop(f"cannot reach {settings.public_url}: {e}") from e


def report(level: str, content: str, detail: str = "") -> None:
    """Send an alert through the website (best effort; the log file is the fallback)."""
    try:
        body = json.dumps({"level": level, "content": content, "detail": detail}).encode()
        status, res = post("/api/alerts/report", body)
        if status != 200:
            log.warning("Alert not accepted (HTTP %s): %s", status, res)
    except Stop as e:
        log.warning("Alert not sent: %s", e)


def move(path: Path, folder: str) -> None:
    dest = settings.inbox_dir / folder
    dest.mkdir(parents=True, exist_ok=True)
    shutil.move(str(path), dest / f"{datetime.now():%Y%m%d-%H%M%S}_{path.name}")


def check_status(status: int, body: dict) -> None:
    if status == 401:
        raise Stop("server rejected INGEST_API_KEY (check backend/.env and Vercel)")
    if status == 503 and body.get("detail") == "maintenance":
        raise Stop("site is in maintenance mode; files stay in inbox")
    if status != 200 and status != 422:
        raise Stop(f"server error {status}: {body.get('detail', body)}")


def upload(path: Path) -> bool:
    """Returns True if the file was imported and its emails still need a retry."""
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        log.error("%s is too large (%d bytes)", path.name, len(raw))
        move(path, "failed")
        report("error", "匯入檔案太大", f"{path.name}：{len(raw)} bytes，上限 {MAX_BYTES} bytes。檔案已移到 inbox/failed。")
        return False
    try:
        json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as e:
        log.error("Invalid JSON in %s: %s", path.name, e)
        move(path, "failed")
        report("error", "匯入檔案不是正確的 JSON", f"{path.name}：{e}\n檔案已移到 inbox/failed。")
        return False

    status, body = post("/api/ingest", raw.decode("utf-8-sig").encode("utf-8"), f"inbox:{path.name}")
    check_status(status, body)
    if status == 422:
        log.error("Failed to import %s: %s", path.name, body.get("detail"))
        move(path, "failed")
        return False

    log.info("Imported %s (%s, %s items)", path.name, body.get("type"), body.get("count"))
    move(path, "processed")
    notify = body.get("notify") or {}
    log.info("Notifications: %s", notify)
    return notify.get("status") == "error" or bool(notify.get("failed"))


def retry_notify(pending: Path) -> None:
    try:
        attempts = int(pending.read_text() or 0) + 1
    except (OSError, ValueError):
        attempts = 1
    status, body = post("/api/notify/run")
    check_status(status, body)
    log.info("Notification retry %d: %s", attempts, body)
    if body.get("status") == "error" or body.get("failed"):
        if attempts >= MAX_NOTIFY_ATTEMPTS:
            log.error("Giving up on notifications after %d attempts", attempts)
            report("error", "通知信重試多次仍失敗，已放棄", f"重試 {attempts} 次。最後一次結果：{body}")
            pending.unlink(missing_ok=True)
        else:
            pending.write_text(str(attempts))
        return
    pending.unlink(missing_ok=True)


# Lists of what the site already has, kept in inbox/state/ for Claude Schedule to read.
STATES = {"acg": "/api/ingest/acg-items", "anime": "/api/ingest/anime-items"}


def state_file(kind: str) -> Path:
    return settings.inbox_dir / "state" / f"{kind}_items.json"


def state_stale(kind: str | None = None) -> bool:
    kinds = [kind] if kind else list(STATES)
    return any(
        not (f := state_file(k)).exists() or time.time() - f.stat().st_mtime > STATE_MAX_AGE for k in kinds
    )


def refresh_state(kind: str) -> None:
    status, body = post(STATES[kind], method="GET")
    check_status(status, body)
    f = state_file(kind)
    f.parent.mkdir(parents=True, exist_ok=True)
    data = {"updated_at": datetime.now().isoformat(timespec="seconds"), "items": body.get("items", [])}
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(f)
    log.info("%s state refreshed (%d items)", kind, len(data["items"]))


def prune() -> None:
    for folder, days in KEEP_DAYS.items():
        for f in (settings.inbox_dir / folder).glob("*.json"):
            try:
                if time.time() - f.stat().st_mtime > days * 86400:
                    f.unlink()
            except OSError:
                pass


def main() -> int:
    inbox = settings.inbox_dir
    inbox.mkdir(parents=True, exist_ok=True)
    pending = inbox / ".notify_pending"
    # Skip files modified in the last 3 s: they may still be being written.
    files = [p for p in sorted(inbox.glob("*.json")) if time.time() - p.stat().st_mtime >= 3]
    if not files and not pending.exists() and not state_stale():
        return 0

    logging.basicConfig(
        filename=inbox / "import.log",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if not settings.public_url or not settings.ingest_api_key:
        log.error("PUBLIC_URL or INGEST_API_KEY missing in backend/.env; nothing uploaded")
        return 1

    prune()
    try:
        touched: set[str] = set()
        for path in files:
            touched |= {k for k in STATES if path.name.lower().startswith(k)}
            if upload(path):
                pending.write_text("0")
        if pending.exists():
            retry_notify(pending)
        for kind in STATES:
            if kind in touched or state_stale(kind):
                refresh_state(kind)
    except Stop as e:
        log.error("Stopped: %s", e)
        return 1
    except Exception:
        log.exception("Inbox upload failed")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
