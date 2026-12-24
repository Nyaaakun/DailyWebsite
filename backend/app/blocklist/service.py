"""Block list: removed content is kept out of later imports.

apply() runs on every import after validation. It drops blocked pictures (keeping whatever is stored),
blocked synopses, blocked ACG items and news articles citing a blocked source, then sends one warning
listing what was left out.
"""
import logging

from pydantic import BaseModel
from sqlmodel import Session, select

from app.blocklist.models import BlockedContent

log = logging.getLogger("blocklist")

KINDS = {"image": "圖片", "acg": "ACG 項目", "synopsis": "動畫簡介", "news_source": "新聞來源"}


def norm(kind: str, value: str) -> str:
    v = value.strip()
    return v.lower().rstrip("/") if kind in ("image", "news_source") else v


def block(session: Session, kind: str, value: str | None, label: str = "") -> None:
    """Add to the list (no commit; the caller commits). Empty values and repeats are ignored."""
    if not value or not value.strip():
        return
    v = norm(kind, value)
    exists = session.exec(select(BlockedContent).where(BlockedContent.kind == kind, BlockedContent.value == v)).first()
    if not exists:
        session.add(BlockedContent(kind=kind, value=v, label=label[:200]))


def _load(session: Session) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {k: set() for k in KINDS}
    for row in session.exec(select(BlockedContent)).all():
        out.setdefault(row.kind, set()).add(row.value)
    return out


def _drop_field(obj: BaseModel, name: str) -> None:
    """Treat a field as not sent: the stored value stays (and a new row gets the default)."""
    setattr(obj, name, None)
    obj.model_fields_set.discard(name)


def apply(session: Session, payload: BaseModel, kind: str) -> list[str]:
    try:
        blocked = _load(session)
    except Exception:
        log.exception("Block list unavailable")
        return []
    if not any(blocked.values()):
        return []
    removed: list[str] = []
    images, synopses = blocked["image"], blocked["synopsis"]

    if kind == "news":
        for cat in ("international", "tech"):
            kept = []
            for a in getattr(payload, cat):
                if any(norm("news_source", s.url) in blocked["news_source"] for s in a.sources):
                    removed.append(f"新聞「{a.title}」：引用了已移除文章的來源，整篇略過")
                    continue
                if a.image_url and norm("image", a.image_url) in images:
                    removed.append(f"新聞「{a.title}」的圖片")
                    a.image_url = None
                kept.append(a)
            setattr(payload, cat, kept)
    elif kind in ("anime", "anime_info"):
        for item in payload.items:
            if item.image_url and norm("image", item.image_url) in images:
                removed.append(f"動畫「{item.title}」的圖片")
                _drop_field(item, "image_url")
            if "synopsis" in item.model_fields_set and norm("synopsis", item.title) in synopses:
                removed.append(f"動畫「{item.title}」的簡介")
                _drop_field(item, "synopsis")
    elif kind == "acg":
        kept = []
        for item in payload.items:
            if norm("acg", item.id) in blocked["acg"]:
                removed.append(f"ACG「{item.title}」（{item.id}）：已移除的項目，整個略過")
                continue
            if item.image_url and norm("image", item.image_url) in images:
                removed.append(f"ACG「{item.title}」的圖片")
                _drop_field(item, "image_url")
            kept.append(item)
        payload.items = kept

    if removed:
        from app.alerts import service as alerts

        alerts.warning(
            "匯入時略過已移除的內容",
            "下列內容之前已由管理者移除（例如處理著作權申請），這次匯入自動略過，其他內容照常匯入。"
            "如果要恢復，請到管理頁的「已移除的內容」解除。\n\n" + "\n".join(removed),
        )
    return removed
