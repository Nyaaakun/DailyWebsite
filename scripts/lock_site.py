"""Emergency stop: switch the website into maintenance mode with MAINTENANCE_KEY.

    python scripts/lock_site.py "原因"
    python scripts/lock_site.py --status

This key can only turn maintenance ON. To turn it off, use the admin page.
Needs PUBLIC_URL and MAINTENANCE_KEY in backend/.env.
"""
import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.config import settings  # noqa: E402


def call(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    req = urllib.request.Request(
        f"{settings.public_url}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        method=method,
        headers={"X-Maintenance-Key": settings.maintenance_key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except ValueError:
            return e.code, {}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not settings.public_url:
        print("backend/.env 缺少 PUBLIC_URL")
        return 2
    if sys.argv[1:] == ["--status"]:
        status, s = call("GET", "/api/maintenance")
    else:
        if not settings.maintenance_key:
            print("backend/.env 缺少 MAINTENANCE_KEY")
            return 2
        status, s = call("POST", "/api/maintenance/lock", {"reason": " ".join(sys.argv[1:])})
    if status != 200:
        print(f"失敗：HTTP {status} {s.get('detail', s)}")
        return 1
    print(f"維護模式：{'開啟' if s['on'] else '關閉'}" + (f"，原因：{s['reason']}" if s.get("reason") else ""))
    if s["on"] and sys.argv[1:] != ["--status"]:
        print("幾秒內生效。解除請到網站管理頁。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
