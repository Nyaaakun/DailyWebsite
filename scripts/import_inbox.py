import json
import logging
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import settings  # noqa: E402

log = logging.getLogger("import_inbox")


MAX_ATTEMPTS = 6


def retry_later(pending: Path, reason: str) -> None:
    try:
        attempts = int(pending.read_text() or 0) + 1
    except (OSError, ValueError):
        attempts = 1
    if attempts >= MAX_ATTEMPTS:
        log.error("Giving up on notifications after %d attempts: %s", attempts, reason)
        pending.unlink(missing_ok=True)
        return
    log.error("Notifications not finished (attempt %d), will retry next run: %s", attempts, reason)
    pending.write_text(str(attempts))


def notify(pending: Path) -> None:
    if not settings.public_url or not settings.ingest_api_key:
        log.warning("PUBLIC_URL or INGEST_API_KEY missing in backend/.env; email notifications skipped")
        pending.unlink(missing_ok=True)
        return
    req = urllib.request.Request(
        f"{settings.public_url}/api/notify/run",
        method="POST",
        headers={"X-API-Key": settings.ingest_api_key},
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as res:
            result = json.load(res)
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        retry_later(pending, str(e))
        return
    log.info("Notifications: %s", result)
    if result.get("status") == "not_configured":
        log.warning("Apps Script is not configured on the server; email notifications skipped")
    elif result.get("failed"):
        retry_later(pending, f"{result['failed']} failed")
        return
    pending.unlink(missing_ok=True)


def main() -> int:
    inbox = settings.inbox_dir
    inbox.mkdir(parents=True, exist_ok=True)
    pending = inbox / ".notify_pending"
    if not any(inbox.glob("*.json")) and not pending.exists():
        return 0

    logging.basicConfig(
        filename=inbox / "import.log",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    from app.db import init_db
    from app.ingest.service import process_inbox

    try:
        init_db()
        if process_inbox():
            pending.write_text("0")
    except Exception:
        logging.exception("Inbox import failed")
        return 1
    if pending.exists():
        notify(pending)
    return 0


if __name__ == "__main__":
    sys.exit(main())
