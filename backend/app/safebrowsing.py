"""Google Safe Browsing lookup for links stored from imports.

check(urls) returns the set of URLs Google lists as malware / phishing / unwanted software,
None when no API key is set, and raises Unavailable when Google could not be reached
(network error, quota). Callers then keep the links: an outage must not block imports.
"""
import json
import logging
import urllib.error
import urllib.parse
import urllib.request

from pydantic import BaseModel

from app.config import settings

log = logging.getLogger("safebrowsing")

BASE = "https://safebrowsing.googleapis.com"
TIMEOUT = 8
V5_BATCH = 50  # URLs per GET request (keeps the query string short)
V4_BATCH = 500  # API maximum per request
THREAT_TYPES = ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"]


class Unavailable(Exception):
    pass


def is_configured() -> bool:
    return bool(settings.safe_browsing_api_key)


def _request(req: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
            return json.loads(res.read() or b"{}")
    except urllib.error.HTTPError as e:
        raise Unavailable(f"HTTP {e.code}: {e.read()[:300].decode('utf-8', 'replace')}") from None
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise Unavailable(str(e)) from None


def _v5(urls: list[str]) -> set[str]:
    bad: set[str] = set()
    for i in range(0, len(urls), V5_BATCH):
        query = urllib.parse.urlencode([("key", settings.safe_browsing_api_key)] + [("urls", u) for u in urls[i:i + V5_BATCH]])
        data = _request(urllib.request.Request(f"{BASE}/v5alpha1/urls:search?{query}"))
        bad |= {t["url"] for t in data.get("threats", []) if t.get("url")}
    return bad


def _v4(urls: list[str]) -> set[str]:
    bad: set[str] = set()
    for i in range(0, len(urls), V4_BATCH):
        body = {
            "client": {"clientId": "daily-website", "clientVersion": "1.0"},
            "threatInfo": {
                "threatTypes": THREAT_TYPES,
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": u} for u in urls[i:i + V4_BATCH]],
            },
        }
        req = urllib.request.Request(
            f"{BASE}/v4/threatMatches:find?key={urllib.parse.quote(settings.safe_browsing_api_key)}",
            data=json.dumps(body).encode(), headers={"Content-Type": "application/json"}, method="POST",
        )
        data = _request(req)
        bad |= {m["threat"]["url"] for m in data.get("matches", []) if m.get("threat", {}).get("url")}
    return bad


def check(urls: list[str]) -> set[str] | None:
    urls = sorted({u for u in urls if u})
    if not is_configured():
        return None
    if not urls:
        return set()
    errors = []
    for name, lookup in (("v5", _v5), ("v4", _v4)):
        try:
            return lookup(urls)
        except Unavailable as e:
            errors.append(f"{name}: {e}")
    log.warning("Safe Browsing unavailable: %s", "; ".join(errors))
    raise Unavailable("\n".join(errors))


URL_FIELDS = ("url", "image_url", "official_url")
KIND_NAMES = {"news": "新聞", "anime": "動畫", "anime_info": "動畫補資料", "acg": "ACG"}


def _norm(u: str) -> str:
    return u.strip().lower().rstrip("/")


def _urls(obj: BaseModel) -> list[str]:
    out = []
    for name in type(obj).model_fields:
        v = getattr(obj, name)
        if name in URL_FIELDS and isinstance(v, str):
            out.append(v)
        elif isinstance(v, BaseModel):
            out += _urls(v)
        elif isinstance(v, list):
            out += [u for x in v if isinstance(x, BaseModel) for u in _urls(x)]
    return out


def _scrub(obj: BaseModel, bad: set[str], label: str, removed: list[str]) -> bool:
    """Clear bad links in place. Returns False when a required link is bad (drop the whole object)."""
    label = getattr(obj, "title", None) or label
    for name, field in type(obj).model_fields.items():
        v = getattr(obj, name)
        if name in URL_FIELDS and isinstance(v, str) and _norm(v) in bad:
            removed.append(f"{label}：{v}")
            if field.is_required():
                return False
            setattr(obj, name, None)
        elif isinstance(v, BaseModel):
            _scrub(v, bad, label, removed)
        elif isinstance(v, list):
            kept = [x for x in v if not isinstance(x, BaseModel) or _scrub(x, bad, label, removed)]
            if len(kept) != len(v):  # only assign on change: ACG treats assigned fields as "sent"
                setattr(obj, name, kept)
    return True


def scrub_payload(payload: BaseModel, kind: str) -> list[str]:
    """Check every link in an import and remove the ones Google lists as malicious.

    Optional links are cleared; a list entry whose required link is bad (e.g. a news source) is removed.
    Sends a warning alert listing what was removed. Never raises.
    """
    from app.alerts import service as alerts

    what = KIND_NAMES.get(kind, kind)
    try:
        found = check(_urls(payload))
    except Unavailable as e:
        alerts.warning("Safe Browsing 檢查無法使用", f"這次匯入的連結沒有經過檢查，照常匯入。\n\n{e}")
        return []
    except Exception:
        log.exception("Safe Browsing check failed")
        alerts.warning("Safe Browsing 檢查發生錯誤", "這次匯入的連結沒有經過檢查，照常匯入。")
        return []
    if not found:
        return []
    removed: list[str] = []
    _scrub(payload, {_norm(u) for u in found}, what, removed)
    alerts.warning(
        f"{what}匯入時擋下惡意連結",
        "Google Safe Browsing 判定下列連結為惡意或釣魚網站，已從資料中移除，其他內容照常匯入：\n\n"
        + ("\n".join(removed) or "（Google 回報的網址對不上匯入資料）\n" + "\n".join(sorted(found))),
    )
    return removed


def scan_database(session, remove: bool = False) -> dict:
    """Check every stored link. With remove=True, flagged links are removed the same way as on import."""
    from sqlmodel import select

    from app.modules.acg.models import AcgItem
    from app.modules.anime.models import Anime, AnimePlatform
    from app.modules.news.models import NewsArticle, NewsSource

    # (label, url, remover)
    found: list[tuple[str, str, object]] = []

    def add(label, url, fix):
        if url:
            found.append((label, url, fix))

    for a in session.exec(select(NewsArticle)).all():
        label = f"新聞 {a.date} {a.title}"
        add(label, a.image_url, lambda a=a: setattr(a, "image_url", None))
        for s in a.sources:
            add(f"{label}（來源 {s.name}）", s.url, lambda s=s: session.delete(s))
    for a in session.exec(select(Anime)).all():
        add(f"動畫 {a.title}", a.official_url, lambda a=a: setattr(a, "official_url", None))
        add(f"動畫 {a.title}（宣傳圖）", a.image_url, lambda a=a: setattr(a, "image_url", None))
        for p in a.platforms:
            add(f"動畫 {a.title}（{p.name}）", p.url, lambda p=p: setattr(p, "url", None))
    for i in session.exec(select(AcgItem)).all():
        label = f"ACG {i.title}（{i.key}）"
        add(label, i.url, lambda i=i: setattr(i, "url", None))
        add(label, i.image_url, lambda i=i: setattr(i, "image_url", None))
        for s in i.sources or []:
            def drop(i=i, u=s.get("url")):
                i.sources = [x for x in i.sources or [] if x.get("url") != u]
            add(f"{label}（來源 {s.get('name')}）", s.get("url"), drop)

    urls = sorted({u for _, u, _ in found})
    if not is_configured():
        return {"configured": False, "checked": 0, "flagged": [], "removed": False}
    bad = {_norm(u) for u in check(urls)}  # raises Unavailable
    flagged = [(label, url, fix) for label, url, fix in found if _norm(url) in bad]
    if remove and flagged:
        for _, _, fix in flagged:
            fix()
        session.commit()
    return {
        "configured": True,
        "checked": len(urls),
        "flagged": [f"{label}：{url}" for label, url, _ in flagged],
        "removed": bool(remove and flagged),
    }
