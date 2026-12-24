from datetime import date as Date, timedelta

from sqlmodel import Session, col, func, select

from app.auth.models import UserAnime
from app.config import settings
from app.inputs import strip_urls
from app.tz import today_tw
from app.db import now
from app.modules.anime.models import Anime, AnimePlatform
from app.modules.anime.schemas import (
    AnimeCardOut,
    AnimeDetailOut,
    AnimeIngest,
    AnimeInfoIngest,
    AnimeSearchOut,
    PlatformOut,
    ScheduleOut,
    TrackedOut,
    TrackedSeasonOut,
    WeekdayColumnOut,
)


def ingest_anime(session: Session, payload: AnimeIngest) -> int:
    count = 0
    skipped: list[str] = []
    for item in payload.items:
        title = item.title.strip()
        anime = session.exec(select(Anime).where(Anime.title == title)).first()
        if anime and (anime.first_seen_date is None or payload.date < anime.first_seen_date):
            anime.first_seen_date = payload.date
        if anime and anime.last_updated_date > payload.date:
            skipped.append(f"{title}（已有 {anime.last_updated_date.isoformat()} 的資料）")
            continue
        if not anime:
            anime = Anime(title=title, last_updated_date=payload.date, weekday=0, first_seen_date=payload.date)
            session.add(anime)

        anime.weekday = payload.date.weekday()
        anime.last_updated_date = payload.date
        sent = item.model_fields_set
        if "episode" in sent:
            anime.latest_episode = "" if item.episode is None else str(item.episode)
        if "synopsis" in sent:
            anime.synopsis = item.synopsis or ""
        if "official_url" in sent:
            anime.official_url = item.official_url
        if "image_url" in sent:
            anime.image_url = item.image_url
        if "premiere_date" in sent:
            anime.premiere_date = item.premiere_date
        if "platforms" in sent:
            anime.platforms = [AnimePlatform(name=p.name, url=p.url) for p in item.platforms or []]
        anime.updated_at = now()
        count += 1
    session.commit()
    if skipped:
        from app.alerts import service as alerts

        alerts.warning(
            "匯入時有動畫因日期較舊被略過",
            f"匯入檔日期：{payload.date.isoformat()}\n被略過的作品：\n" + "\n".join(f"  {s}" for s in skipped),
        )
    return count


def ingest_anime_info(session: Session, payload: AnimeInfoIngest) -> int:
    """Fill in details (picture, platforms, site, synopsis, premiere) of shows that already exist.

    Unlike a daily import it never changes the weekday, update date or episode, so the schedule and
    the tracked-show mail are unaffected. Titles that do not exist yet are skipped and reported.
    """
    count = 0
    missing: list[str] = []
    for item in payload.items:
        title = item.title.strip()
        anime = session.exec(select(Anime).where(Anime.title == title)).first()
        if not anime:
            missing.append(title)
            continue
        sent = item.model_fields_set
        if "synopsis" in sent:
            anime.synopsis = item.synopsis or ""
        if "official_url" in sent:
            anime.official_url = item.official_url
        # Backfill only adds or replaces a picture: null or an unusable link keeps the one already there.
        if item.image_url:
            anime.image_url = item.image_url
        if "premiere_date" in sent:
            anime.premiere_date = item.premiere_date
        if "platforms" in sent:
            anime.platforms = [AnimePlatform(name=p.name, url=p.url) for p in item.platforms or []]
        anime.updated_at = now()
        count += 1
    session.commit()
    if missing:
        from app.alerts import service as alerts

        alerts.warning(
            "補資料時有作品找不到",
            "anime_info 只會更新已經存在的作品，下列名稱在網站上找不到，已略過（請確認寫法和每日匯入一致）：\n"
            + "\n".join(f"  {t}" for t in missing),
        )
    return count


def known(session: Session) -> list[dict]:
    """Compact list of every show, written locally so Claude Schedule can backfill with exact titles."""
    return [
        {
            "title": a.title,
            "last_updated_date": a.last_updated_date,
            "premiere_date": a.premiere_date,
            "image_url": a.image_url,
            "has_image": bool(a.image_url),
            "has_synopsis": bool(strip_urls(a.synopsis)),
            "has_official_url": bool(a.official_url),
            "platforms": [{"name": p.name, "has_url": bool(p.url)} for p in a.platforms],
        }
        for a in session.exec(select(Anime).order_by(Anime.title)).all()
    ]


def tracked_ids(session: Session, user_id: int) -> set[int]:
    return set(session.exec(
        select(UserAnime.anime_id).where(UserAnime.user_id == user_id, UserAnime.is_tracked == True)  # noqa: E712
    ).all())


def get_schedule(session: Session, user_id: int, today: Date | None = None) -> ScheduleOut:
    today = today or today_tw()
    cutoff = today - timedelta(days=settings.anime_hide_after_days)
    visible = session.exec(select(Anime).where(Anime.last_updated_date >= cutoff)).all()
    mine = tracked_ids(session, user_id)

    columns = []
    for weekday in range(7):
        in_col = [a for a in visible if a.weekday == weekday]
        latest = max((a.last_updated_date for a in in_col), default=None)
        cards = [
            AnimeCardOut(
                id=a.id,
                title=a.title,
                latest_episode=a.latest_episode,
                last_updated_date=a.last_updated_date,
                is_tracked=a.id in mine,
                is_stale=a.last_updated_date < latest,
            )
            for a in in_col
        ]
        cards.sort(key=lambda c: (not c.is_tracked, c.is_stale, c.title))
        columns.append(WeekdayColumnOut(weekday=weekday, latest_import_date=latest, items=cards))

    return ScheduleOut(
        today=today,
        today_weekday=today.weekday(),
        hide_after_days=settings.anime_hide_after_days,
        columns=columns,
    )


def latest_updates(session: Session, user_id: int) -> tuple[Date | None, list[Anime]]:
    latest = session.exec(
        select(Anime.last_updated_date).order_by(Anime.last_updated_date.desc())
    ).first()
    if not latest:
        return None, []
    items = session.exec(
        select(Anime).where(Anime.last_updated_date == latest).order_by(Anime.title)
    ).all()
    mine = tracked_ids(session, user_id)
    items = sorted(items, key=lambda a: a.id not in mine)
    return latest, items


def search(session: Session, user_id: int, q: str, limit: int) -> list[AnimeSearchOut]:
    from app.inputs import one_line

    q = one_line(q)
    if not q:
        return []
    # Escape LIKE wildcards so "%" or "_" typed in the search box match literally.
    literal = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    rows = session.exec(
        select(Anime)
        .where(col(Anime.title).ilike(f"%{literal}%", escape="\\"))
        .order_by(col(Anime.title).ilike(f"{literal}%", escape="\\").desc(), col(Anime.last_updated_date).desc())
        .limit(limit)
    ).all()
    mine = tracked_ids(session, user_id)
    return [
        AnimeSearchOut(
            id=a.id,
            title=a.title,
            weekday=a.weekday,
            latest_episode=a.latest_episode,
            last_updated_date=a.last_updated_date,
            is_tracked=a.id in mine,
        )
        for a in rows
    ]


SEASON_NAMES = ("冬", "春", "夏", "秋")
SEASON_MONTHS = ("1–3 月", "4–6 月", "7–9 月", "10–12 月")


def start_date(a: Anime) -> Date:
    return a.premiere_date or a.first_seen_date or a.created_at.date()


def season_of(d: Date) -> tuple[int, int]:
    return d.year, (d.month - 1) // 3


def season_label(d: Date) -> str:
    year, q = season_of(d)
    return f"{year} {SEASON_NAMES[q]}季"


def _by_season(items: list[Anime], tracked: set[int], ratings: dict[int, int | None], key) -> TrackedOut:
    """Group shows by the season they started in, newest season first; `key` orders shows within a season."""
    groups: dict[tuple[int, int], list[Anime]] = {}
    for a in items:
        groups.setdefault(season_of(start_date(a)), []).append(a)
    seasons = [
        TrackedSeasonOut(
            key=f"{year}-{q + 1}",
            label=f"{year} {SEASON_NAMES[q]}季",
            months=SEASON_MONTHS[q],
            items=[
                AnimeCardOut(
                    id=a.id,
                    title=a.title,
                    latest_episode=a.latest_episode,
                    last_updated_date=a.last_updated_date,
                    is_tracked=a.id in tracked,
                    is_stale=False,
                    rating=ratings.get(a.id),
                    image_url=a.image_url,
                )
                for a in sorted(groups[(year, q)], key=key)
            ],
        )
        for (year, q) in sorted(groups, reverse=True)
    ]
    return TrackedOut(total=len(items), seasons=seasons)


def tracked(session: Session, user_id: int) -> TrackedOut:
    rows = session.exec(
        select(Anime, UserAnime.rating)
        .join(UserAnime, UserAnime.anime_id == Anime.id)
        .where(UserAnime.user_id == user_id, UserAnime.is_tracked == True)  # noqa: E712
    ).all()
    items = [a for a, _ in rows]
    ratings = {a.id: r for a, r in rows}
    return _by_season(items, {a.id for a in items}, ratings, lambda a: (-(ratings[a.id] or 0), start_date(a), a.title))


def all_by_season(session: Session, user_id: int) -> TrackedOut:
    """Every show ever imported, hidden ones included, with this user's tracking and ratings."""
    items = list(session.exec(select(Anime)).all())
    states = session.exec(select(UserAnime).where(UserAnime.user_id == user_id)).all()
    tracked = {s.anime_id for s in states if s.is_tracked}
    ratings = {s.anime_id: s.rating for s in states}
    # The page lists these by last update; within a season they are newest update first too.
    return _by_season(items, tracked, ratings, lambda a: (-a.last_updated_date.toordinal(), a.title))


def rating_stats(session: Session, anime_id: int) -> tuple[float | None, int]:
    """Average of every user's rating for a show, and how many rated it."""
    avg, count = session.exec(
        select(func.avg(UserAnime.rating), func.count(UserAnime.rating)).where(
            UserAnime.anime_id == anime_id, col(UserAnime.rating).is_not(None)
        )
    ).one()
    return (round(float(avg), 1) if count else None), count


def to_detail(a: Anime, state: UserAnime | None, stats: tuple[float | None, int] = (None, 0)) -> AnimeDetailOut:
    return AnimeDetailOut(
        id=a.id,
        title=a.title,
        weekday=a.weekday,
        latest_episode=a.latest_episode,
        last_updated_date=a.last_updated_date,
        synopsis=strip_urls(a.synopsis),  # also hides addresses in synopses stored before the filter
        official_url=a.official_url,
        image_url=a.image_url,
        premiere_date=a.premiere_date,
        start_season=season_label(start_date(a)),
        is_tracked=bool(state and state.is_tracked),
        rating=state.rating if state else None,
        avg_rating=stats[0],
        rating_count=stats[1],
        platforms=[PlatformOut(name=p.name, url=p.url) for p in a.platforms],
    )


def get_state(session: Session, user_id: int, anime_id: int) -> UserAnime | None:
    return session.get(UserAnime, (user_id, anime_id))


def update_state(session: Session, user_id: int, anime: Anime, **changes) -> UserAnime | None:
    state = get_state(session, user_id, anime.id) or UserAnime(user_id=user_id, anime_id=anime.id)
    for k, v in changes.items():
        setattr(state, k, v)
    if state.is_tracked or state.rating is not None:
        session.add(state)
        session.commit()
        return state
    if state in session:
        session.delete(state)
        session.commit()
    return None
