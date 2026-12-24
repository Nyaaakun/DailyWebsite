from datetime import date as Date

from sqlmodel import Session, col, delete, func, or_, select

from app.modules.news.models import NewsArticle, NewsSource
from app.modules.news.schemas import (
    ArticleOut,
    ArticleSummaryOut,
    NewsDayOut,
    NewsIngest,
    NewsPageOut,
    SourceOut,
)

CATEGORIES = ("international", "tech")
KEEP_DAYS = 365  # older news is deleted by cleanup() (daily check)


def cleanup(session: Session, today: Date | None = None) -> int:
    from datetime import timedelta

    from app.tz import today_tw

    cutoff = (today or today_tw()) - timedelta(days=KEEP_DAYS)
    old_ids = select(NewsArticle.id).where(NewsArticle.date < cutoff)
    session.exec(delete(NewsSource).where(col(NewsSource.article_id).in_(old_ids)))
    result = session.exec(delete(NewsArticle).where(NewsArticle.date < cutoff))
    session.commit()
    return result.rowcount or 0


def ingest_news(session: Session, payload: NewsIngest) -> int:
    old_ids = select(NewsArticle.id).where(NewsArticle.date == payload.date)
    session.exec(delete(NewsSource).where(col(NewsSource.article_id).in_(old_ids)))
    session.exec(delete(NewsArticle).where(NewsArticle.date == payload.date))

    count = 0
    for category in CATEGORIES:
        for order, item in enumerate(getattr(payload, category), start=1):
            article = NewsArticle(
                date=payload.date,
                category=category,
                order=order,
                title=item.title,
                summary=item.summary,
                content=item.content,
                analysis=item.analysis,
                image_url=item.image_url,
                sources=[NewsSource(name=s.name, url=s.url) for s in item.sources],
            )
            session.add(article)
            count += 1
    session.commit()
    return count


def _summary(a: NewsArticle) -> ArticleSummaryOut:
    return ArticleSummaryOut.model_validate(a, from_attributes=True)


def list_days(session: Session, page: int, days_per_page: int) -> NewsPageOut:
    total_days = session.exec(select(func.count(func.distinct(NewsArticle.date)))).one()
    dates = session.exec(
        select(NewsArticle.date)
        .distinct()
        .order_by(col(NewsArticle.date).desc())
        .offset((page - 1) * days_per_page)
        .limit(days_per_page)
    ).all()

    days = []
    if dates:
        articles = session.exec(
            select(NewsArticle)
            .where(col(NewsArticle.date).in_(dates))
            .order_by(NewsArticle.order)
        ).all()
        by_date: dict[Date, NewsDayOut] = {
            d: NewsDayOut(date=d, international=[], tech=[]) for d in dates
        }
        for a in articles:
            getattr(by_date[a.date], a.category).append(_summary(a))
        days = [by_date[d] for d in dates]

    total_pages = max(1, -(-total_days // days_per_page))
    return NewsPageOut(days=days, page=page, total_pages=total_pages)


def search(session: Session, q: str, limit: int) -> list[ArticleSummaryOut]:
    """Articles whose title, summary or body contains `q`, newest first; title matches rank higher."""
    from app.inputs import one_line

    q = one_line(q)
    if not q:
        return []
    # Escape LIKE wildcards so "%" or "_" typed in the search box match literally.
    pattern = "%" + q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
    like = lambda c: col(c).ilike(pattern, escape="\\")  # noqa: E731
    rows = session.exec(
        select(NewsArticle)
        .where(or_(like(NewsArticle.title), like(NewsArticle.summary), like(NewsArticle.content)))
        .order_by(like(NewsArticle.title).desc(), col(NewsArticle.date).desc(), NewsArticle.category, NewsArticle.order)
        .limit(limit)
    ).all()
    return [_summary(a) for a in rows]


def latest_day(session: Session) -> NewsDayOut | None:
    result = list_days(session, page=1, days_per_page=1)
    return result.days[0] if result.days else None


def get_article(session: Session, article_id: int) -> ArticleOut | None:
    a = session.get(NewsArticle, article_id)
    if not a:
        return None
    same_day = session.exec(
        select(NewsArticle.id, NewsArticle.title)
        .where(NewsArticle.date == a.date)
        .order_by(NewsArticle.category, NewsArticle.order)
    ).all()
    pos = [row[0] for row in same_day].index(a.id)
    prev = same_day[pos - 1] if pos > 0 else None
    nxt = same_day[pos + 1] if pos + 1 < len(same_day) else None
    return ArticleOut(
        **_summary(a).model_dump(),
        content=a.content,
        analysis=a.analysis,
        sources=[SourceOut(name=s.name, url=s.url) for s in a.sources],
        prev_id=prev[0] if prev else None,
        next_id=nxt[0] if nxt else None,
        prev_title=prev[1] if prev else None,
        next_title=nxt[1] if nxt else None,
    )
