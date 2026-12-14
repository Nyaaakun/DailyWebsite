import logging
import re
from datetime import date as Date, datetime, timedelta, timezone

from sqlmodel import Session, func, select

from app.auth.models import User
from app.auth.service import is_allowed
from app.config import settings
from app.modules.anime.models import Anime
from app.modules.anime.service import tracked_ids
from app.modules.news.models import NewsArticle
from app.notify import mailer
from app.notify.models import NotificationLog, Subscription

log = logging.getLogger("notify")

TAIPEI = timezone(timedelta(hours=8))
WEEKDAYS = ("週一", "週二", "週三", "週四", "週五", "週六", "週日")
MAX_AGE_DAYS = {"news": 2, "anime": 3}
BATCH = 20


def today_tw() -> Date:
    return datetime.now(TAIPEI).date()


def _md(d: Date) -> str:
    return f"{d.month}/{d.day}"


def _footer(path: str, page: str) -> list[str]:
    lines = ["", "—"]
    if settings.public_url:
        lines.append(f"打開網站：{settings.public_url}{path}")
    lines.append(f"不想再收到這封信：到網站的{page}頁按「已訂閱」取消訂閱。")
    return lines


def format_episode(ep: str) -> str:
    ep = (ep or "").strip()
    if not ep:
        return "第?集（集數未確認）"
    m = re.match(r"^(\d+(?:\.\d+)?|[?？])\s*(.*)$", ep)
    return f"第{m[1]}集{m[2]}" if m else ep


def compose_anime(session: Session, user: User, day: Date) -> dict:
    mine = tracked_ids(session, user.id)
    items = [a for a in session.exec(select(Anime).where(Anime.last_updated_date == day)).all() if a.id in mine]
    items.sort(key=lambda a: a.title)
    yesterday = day == today_tw() - timedelta(days=1)
    when = f"昨天（{_md(day)} {WEEKDAYS[day.weekday()]}）" if yesterday else f"{_md(day)}（{WEEKDAYS[day.weekday()]}）"

    if not items:
        subject = f"追番提醒 {_md(day)}（無更新）"
        lines = ["今日無更新", "", f"{when}你追蹤的作品沒有新的集數。"]
    else:
        subject = f"追番提醒 {_md(day)}" + ("（昨天更新）" if yesterday else "")
        lines = [f"{when}更新：", ""]
        for a in items:
            platforms = " / ".join(p.name for p in a.platforms) or "台灣平台未確認"
            lines.append(f"{a.title} {format_episode(a.latest_episode)} — {platforms}")
    lines += _footer("/anime", "動畫")
    return {"to": user.email, "subject": subject, "text": "\n".join(lines)}


NEWS_LABELS = {"international": "國際新聞摘要", "tech": "科技新聞摘要"}


def compose_news(session: Session, user: User, day: Date, category: str) -> dict | None:
    articles = session.exec(
        select(NewsArticle).where(NewsArticle.date == day, NewsArticle.category == category).order_by(NewsArticle.order)
    ).all()
    if not articles:
        return None
    lines: list[str] = []
    for a in articles:
        lines += [f"{a.order}. {a.title}", "", a.content.strip(), "", f"觀點：{a.analysis.strip()}", ""]
    lines.append("Sources")
    for a in articles:
        lines += [f"[{a.order}] {src.name}" for src in a.sources]
    lines += _footer("/news", "新聞")
    return {"to": user.email, "subject": f"{NEWS_LABELS[category]} {day.isoformat()}", "text": "\n".join(lines)}


MESSAGES = {
    "news": [
        ("news_international", lambda s, u, d: compose_news(s, u, d, "international")),
        ("news_tech", lambda s, u, d: compose_news(s, u, d, "tech")),
    ],
    "anime": [("anime", compose_anime)],
}


def latest_date(session: Session, kind: str) -> Date | None:
    if kind == "news":
        return session.exec(select(func.max(NewsArticle.date))).one()
    return session.exec(select(func.max(Anime.last_updated_date))).one()


def run(session: Session) -> dict:
    if not mailer.is_configured():
        return {"status": "not_configured", "sent": 0, "failed": 0}

    pending: list[tuple[User, str, Date, dict]] = []
    for kind, builders in MESSAGES.items():
        day = latest_date(session, kind)
        if not day or day < today_tw() - timedelta(days=MAX_AGE_DAYS[kind]):
            continue
        users = session.exec(
            select(User).join(Subscription, Subscription.user_id == User.id).where(Subscription.kind == kind)
        ).all()
        for user in users:
            if not is_allowed(session, user.email):
                continue
            for log_kind, build in builders:
                if session.get(NotificationLog, (user.id, log_kind, day)):
                    continue
                msg = build(session, user, day)
                if msg:
                    pending.append((user, log_kind, day, msg))

    sent = failed = 0
    for i in range(0, len(pending), BATCH):
        chunk = pending[i:i + BATCH]
        try:
            results = mailer.send_batch([msg for *_, msg in chunk])
        except mailer.MailerError as e:
            log.error("%s", e)
            failed += len(chunk)
            continue
        for (user, kind, day, _), ok in zip(chunk, results):
            if ok:
                session.add(NotificationLog(user_id=user.id, kind=kind, ref_date=day))
                sent += 1
            else:
                failed += 1
        session.commit()
    log.info("Notifications sent=%d failed=%d", sent, failed)
    return {"status": "ok", "sent": sent, "failed": failed}


def safe_run() -> dict:
    from app.db import engine

    try:
        with Session(engine) as session:
            return run(session)
    except Exception:
        log.exception("Notification run failed")
        return {"status": "error", "sent": 0, "failed": 0}
