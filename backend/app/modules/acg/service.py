from datetime import date as Date, timedelta

from sqlalchemy import and_, delete, func, not_, or_
from sqlmodel import Session, col, select

from app.auth.models import UserAnime, utcnow
from app.modules.anime.models import Anime
from app.modules.acg.models import AcgItem, AcgTrack
from app.modules.acg.schemas import AcgIngest, AcgItemOut, AcgListOut, SourceOut
from app.tz import today_tw

KIND_LABELS = {"movie": "電影", "game": "遊戲", "book": "書", "event": "活動", "concert": "演唱會", "goods": "周邊"}
START_WORDS = {"movie": "上映", "game": "發售", "book": "出版", "event": "開始", "concert": "開演", "goods": "發售"}
PAST_LIMIT = 1000  # past items are only fetched while searching
RECENT_DAYS = 7  # releases without an end date stay under "upcoming" this long
KEEP_DAYS = 365  # items that ended longer ago are deleted by cleanup()

# Optional fields: (default when the producer sends null)
FIELDS = {
    "region": "tw", "starts_on": None, "ends_on": None, "sale_on": None, "sale_note": "", "date_note": "", "status": "scheduled",
    "location": "", "platforms": [], "related": "", "summary": "", "url": None, "image_url": None, "sources": [],
}


def ingest_acg(session: Session, payload: AcgIngest) -> int:
    count = 0
    for item in payload.items:
        key = item.id.strip()
        row = session.exec(select(AcgItem).where(AcgItem.key == key)).first()
        if not row:
            row = AcgItem(key=key, kind=item.kind, title=item.title)
            session.add(row)
        row.kind = item.kind
        row.title = item.title.strip()
        sent = item.model_fields_set
        for name, default in FIELDS.items():
            if name not in sent and row.id is not None:
                continue  # not given: keep the stored value
            value = getattr(item, name)
            if name == "sources":
                value = [s.model_dump() for s in value or []]
            elif name == "platforms":
                value = [p.strip() for p in value or [] if p and p.strip()]
            elif isinstance(value, str):
                value = value.strip()
            setattr(row, name, default if value is None else value)
        row.updated_at = utcnow()
        count += 1
    session.commit()
    return count


def _norm(s: str) -> str:
    return "".join(s.split()).lower()


def tracked_anime_titles(session: Session, user_id: int) -> list[str]:
    titles = session.exec(
        select(Anime.title).join(UserAnime, UserAnime.anime_id == Anime.id)
        .where(UserAnime.user_id == user_id, UserAnime.is_tracked == True)  # noqa: E712
    ).all()
    return [t for t in (_norm(t) for t in titles) if len(t) >= 2]


def related_to(item: AcgItem, anime_titles: list[str]) -> bool:
    """An anime title appears in the item's title/related work, or the related work names that anime."""
    related, title = _norm(item.related), _norm(item.title)
    return any(t in title or (related and (t in related or (len(related) >= 2 and related in t))) for t in anime_titles)


def tracked_ids(session: Session, user_id: int) -> set[int]:
    return set(session.exec(select(AcgTrack.item_id).where(AcgTrack.user_id == user_id)).all())


def to_out(item: AcgItem, tracked: set[int], anime_titles: list[str]) -> AcgItemOut:
    return AcgItemOut(
        id=item.id, kind=item.kind, region=item.region, title=item.title, starts_on=item.starts_on,
        ends_on=item.ends_on, sale_on=item.sale_on, sale_note=item.sale_note or "", date_note=item.date_note, status=item.status, location=item.location,
        platforms=item.platforms or [], related=item.related, summary=item.summary, url=item.url,
        image_url=item.image_url, sources=[SourceOut(**s) for s in item.sources or []],
        is_tracked=item.id in tracked, related_tracked=related_to(item, anime_titles),
    )


def last_day():
    return func.coalesce(AcgItem.ends_on, AcgItem.starts_on)


def _upcoming(today: Date):
    recent = and_(col(AcgItem.ends_on).is_(None), AcgItem.starts_on >= today - timedelta(days=RECENT_DAYS))
    return or_(col(AcgItem.starts_on).is_(None), last_day() >= today, recent, AcgItem.sale_on >= today)


def known(session: Session, today: Date | None = None) -> list[dict]:
    """Compact list of current items, written locally for Claude Schedule to reuse ids."""
    today = today or today_tw()
    items = session.exec(select(AcgItem).where(_upcoming(today)).order_by(AcgItem.key)).all()
    return [
        {"id": i.key, "kind": i.kind, "region": i.region, "title": i.title, "starts_on": i.starts_on,
         "ends_on": i.ends_on, "sale_on": i.sale_on, "date_note": i.date_note, "status": i.status,
         "image_url": i.image_url, "has_image": bool(i.image_url)}
        for i in items
    ]


def cleanup(session: Session, today: Date | None = None) -> int:
    """Delete items that ended more than KEEP_DAYS ago (and their tracking rows)."""
    today = today or today_tw()
    ids = session.exec(select(AcgItem.id).where(last_day() < today - timedelta(days=KEEP_DAYS))).all()
    if ids:
        session.exec(delete(AcgTrack).where(col(AcgTrack.item_id).in_(ids)))
        session.exec(delete(AcgItem).where(col(AcgItem.id).in_(ids)))
        session.commit()
    return len(ids)


def listing(session: Session, user_id: int, past: bool = False, today: Date | None = None) -> AcgListOut:
    today = today or today_tw()
    q = select(AcgItem)
    if past:
        q = q.where(not_(_upcoming(today))).order_by(last_day().desc()).limit(PAST_LIMIT)
    else:
        q = q.where(_upcoming(today))
    items = session.exec(q).all()
    if not past:
        items = sorted(items, key=lambda i: (i.starts_on is None, i.starts_on or Date.max, i.title))
    tracked, titles = tracked_ids(session, user_id), tracked_anime_titles(session, user_id)
    return AcgListOut(today=today, items=[to_out(i, tracked, titles) for i in items])


def set_tracked(session: Session, user_id: int, item: AcgItem, on: bool) -> AcgItemOut:
    row = session.get(AcgTrack, (user_id, item.id))
    if on and not row:
        session.add(AcgTrack(user_id=user_id, item_id=item.id))
    elif not on and row:
        session.delete(row)
    session.commit()
    return to_out(item, tracked_ids(session, user_id), tracked_anime_titles(session, user_id))


def this_week(session: Session, user_id: int, today: Date | None = None) -> list[AcgItem]:
    """Not cancelled, running now or starting within 7 days. Tracked / related first."""
    today = today or today_tw()
    items = session.exec(
        select(AcgItem).where(
            AcgItem.status != "cancelled",
            col(AcgItem.starts_on).is_not(None),
            AcgItem.starts_on <= today + timedelta(days=7),
            last_day() >= today,
        )
    ).all()
    tracked, titles = tracked_ids(session, user_id), tracked_anime_titles(session, user_id)
    return sorted(items, key=lambda i: (not (i.id in tracked or related_to(i, titles)), i.starts_on, i.title))


def reminders(session: Session, user_id: int, day: Date) -> list[tuple[AcgItem, str]]:
    """Tracked items whose ticket sale opens, that start, or (multi-day events) end, the day after `day`."""
    tomorrow = day + timedelta(days=1)
    items = session.exec(
        select(AcgItem).join(AcgTrack, AcgTrack.item_id == AcgItem.id).where(
            AcgTrack.user_id == user_id,
            AcgItem.status != "cancelled",
            or_(AcgItem.sale_on == tomorrow, AcgItem.starts_on == tomorrow, AcgItem.ends_on == tomorrow),
        )
    ).all()
    out = []
    for i in sorted(items, key=lambda i: i.title):
        if i.sale_on == tomorrow:
            out.append((i, "明天開賣"))
        if i.starts_on == tomorrow:
            out.append((i, f"明天{START_WORDS.get(i.kind, '開始')}"))
        elif i.ends_on == tomorrow and i.ends_on != i.starts_on:
            out.append((i, "明天是最後一天"))
    return out
