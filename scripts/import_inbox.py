import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import settings  # noqa: E402


def main() -> int:
    inbox = settings.inbox_dir
    inbox.mkdir(parents=True, exist_ok=True)
    if not any(inbox.glob("*.json")):
        return 0

    logging.basicConfig(
        filename=inbox / "import.log",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    from app.ingest.service import process_inbox

    try:
        process_inbox()
    except Exception:
        logging.exception("Inbox import failed")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
