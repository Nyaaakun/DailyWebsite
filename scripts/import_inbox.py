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
STATE_MAX_AGE = 20 * 3600  # refresh the state files at least this often
KEEP_DAYS = {"processed": 30, "failed": 90}

# Picture checks: a link only counts if a browser on our site could actually show it.
IMAGE_TIMEOUT = 15
IMAGE_MAX_BYTES = 2_000_000  # cards are ~200 px wide; bigger key visuals only slow the page down
IMAGE_RECHECK = {True: 7 * 86400, False: 86400}  # good pictures are re-tested weekly, bad ones daily
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
IMAGE_MAGIC = (b"\xff\xd8\xff", b"\x89PNG", b"GIF8", b"RIFF", b"\x00\x00\x00")  # jpg png gif webp avif


def image_problem(url: str) -> str | None:
    """None if the picture loads; otherwise a short reason in Chinese."""
    req = urllib.request.Request(url, headers={"User-Agent": BROWSER_UA, "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=IMAGE_TIMEOUT) as res:
            ctype = (res.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            corp = (res.headers.get("Cross-Origin-Resource-Policy") or "").strip().lower()
            size = int(res.headers.get("Content-Length") or 0)
            head = res.read(16)
    except urllib.error.HTTPError as e:
        # Only "gone" is certain. 401/403/429/5xx often mean the host blocks scripts but still serves
        # real browsers (seen with sylvanianfamilies.com), so those count as fine rather than broken.
        if e.code in (404, 410):
            return f"HTTP {e.code}，網址不存在"
        log.info("Picture check inconclusive (HTTP %s), kept: %s", e.code, url)
        return None
    except ValueError:
        return "網址格式不正確"
    except Exception as e:  # timeouts, DNS, TLS: may be our network, so keep the picture
        log.info("Picture check inconclusive (%s), kept: %s", type(e).__name__, url)
        return None
    if corp in ("same-origin", "same-site"):
        return "官網只准自己的網站使用這張圖（Cross-Origin-Resource-Policy）"
    if not ctype.startswith("image/") and not head.startswith(IMAGE_MAGIC):
        return f"不是圖片（{ctype or '沒有標示類型'}）"
    if ctype == "image/svg+xml":
        return "是 svg，網站不接受"
    if size > IMAGE_MAX_BYTES:
        return f"檔案太大（{size / 1_000_000:.1f} MB，上限 {IMAGE_MAX_BYTES // 1_000_000} MB），載入太慢"
    return None


class ImageChecker:
    """Caches results in inbox/state/image_check.json so each link is fetched at most daily/weekly."""

    def __init__(self) -> None:
        self.file = settings.inbox_dir / "state" / "image_check.json"
        try:
            self.cache: dict = json.loads(self.file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.cache = {}

    def problem(self, url: str) -> str | None:
        hit = self.cache.get(url)
        if hit and time.time() - hit["at"] < IMAGE_RECHECK[hit["problem"] is None]:
            return hit["problem"]
        p = image_problem(url)
        self.cache[url] = {"problem": p, "at": int(time.time())}
        return p

    def save(self) -> None:
        week = time.time() - 30 * 86400
        self.cache = {u: v for u, v in self.cache.items() if v["at"] > week}
        self.file.parent.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.cache, ensure_ascii=False, indent=1), encoding="utf-8")


def drop_bad_images(data: dict, checker: ImageChecker) -> list[str]:
    """Remove picture links that would not show on the site, before the file is uploaded.

    The field is removed rather than set to null, so a picture the site already has is kept.
    """
    dropped = []
    for item in data.get("items") or []:
        url = item.get("image_url") if isinstance(item, dict) else None
        if isinstance(url, str) and url.strip():
            p = checker.problem(url.strip())
            if p:
                del item["image_url"]
                dropped.append(f"{item.get('title') or item.get('id')}：{p}\n  {url}")
    return dropped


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
        data = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as e:
        log.error("Invalid JSON in %s: %s", path.name, e)
        move(path, "failed")
        report("error", "匯入檔案不是正確的 JSON", f"{path.name}：{e}\n檔案已移到 inbox/failed。")
        return False

    payload = raw.decode("utf-8-sig").encode("utf-8")
    if isinstance(data, dict) and data.get("type") in ("acg", "anime", "anime_info"):
        checker = ImageChecker()
        dropped = drop_bad_images(data, checker)
        checker.save()
        if dropped:
            payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
            log.warning("%s: %d picture link(s) dropped before upload", path.name, len(dropped))
            report(
                "warning",
                "匯入前拿掉了顯示不出來的宣傳圖",
                f"{path.name}：下列圖片在網站上會顯示不出來，已從檔案拿掉（網站上原有的圖不受影響），其他資料照常匯入。\n\n"
                + "\n".join(dropped)[:15000],
            )

    status, body = post("/api/ingest", payload, f"inbox:{path.name}")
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


def mark_images(items: list[dict]) -> list[dict]:
    """Test each item's picture. has_image is true only if it would really show on the site;
    image_broken marks a link that exists but fails, with the reason in image_problem.
    The link itself is left out of the state file. Items from a server that sends no image_url keep has_image."""
    checker = ImageChecker()
    for i in items:
        if "image_url" not in i:
            i["image_broken"] = False
            continue
        url = i.pop("image_url")
        problem = checker.problem(url) if url else None
        i["has_image"] = bool(url) and problem is None
        i["image_broken"] = bool(url) and problem is not None
        if problem:
            i["image_problem"] = problem
    checker.save()
    return items


def anime_state(items: list[dict]) -> list[dict]:
    """Only shows still on the schedule (updated within ANIME_HIDE_AFTER_DAYS), pictures tested."""
    cutoff = datetime.now().date().toordinal() - settings.anime_hide_after_days
    return mark_images(
        [i for i in items if datetime.fromisoformat(str(i["last_updated_date"])).date().toordinal() >= cutoff]
    )


def refresh_state(kind: str) -> None:
    status, body = post(STATES[kind], method="GET")
    check_status(status, body)
    items = body.get("items", [])
    items = anime_state(items) if kind == "anime" else mark_images(items)
    f = state_file(kind)
    f.parent.mkdir(parents=True, exist_ok=True)
    data = {"updated_at": datetime.now().isoformat(timespec="seconds"), "items": items}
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
