import logging
import re
from datetime import date as Date, timedelta

from sqlmodel import Session, func, select

from app.auth.models import User
from app.auth.service import is_allowed
from app.config import settings
from app.modules.anime.models import Anime
from app.modules.anime.service import tracked_ids
from app.modules.news.models import NewsArticle
from app.alerts import service as alerts
from app.notify import mailer, render
from app.notify.models import NotificationLog, Subscription
from app.tz import today_tw

log = logging.getLogger("notify")

WEEKDAYS = ("週一", "週二", "週三", "週四", "週五", "週六", "週日")
MAX_AGE_DAYS = {"news": 2, "anime": 3}
BATCH = 20


def _footer(path: str, page: str) -> list[str]:
    lines = ["", "────────"]
    if settings.public_url:
        lines.append(f"打開網站：{settings.public_url}{path}")
    lines.append(f"不想再收到這封信：到網站的{page}頁按「已訂閱」取消訂閱。")
    return lines


def _site(path: str) -> str | None:
    return f"{settings.public_url}{path}" if settings.public_url else None


def format_episode(ep: str) -> str:
    """Same short label as the website; an unknown episode ("?" or empty) reads "最新一集"."""
    text = re.sub(r"[（(][^）)]*(通算|未確認)[^）)]*[）)]", "", ep or "").strip()
    if not text or re.fullmatch(r"[?？]+", text):
        return "最新一集"
    m = re.match(r"^(\d+(?:\.\d+)?)\s*(.*)$", text)
    if not m:
        return text
    rest = re.sub(r"^[（(]\s*完\s*[）)]$", "完", m[2]).strip()
    return f"第 {m[1]} 集" + (f" {rest}" if rest else "")


def compose_anime(session: Session, user: User, day: Date) -> dict | None:
    """The user's tracked shows updated on `day`. None (no mail) if none of them were."""
    mine = tracked_ids(session, user.id)
    items = [a for a in session.exec(select(Anime).where(Anime.last_updated_date == day)).all() if a.id in mine]
    if not items:
        return None
    items.sort(key=lambda a: a.title)
    yesterday = day == today_tw() - timedelta(days=1)
    weekday = WEEKDAYS[day.weekday()]
    when = f"昨天（{day.isoformat()} {weekday}）" if yesterday else f"{day.isoformat()}（{weekday}）"

    subject = f"追番提醒 {day.isoformat()}" + ("（昨天更新）" if yesterday else "")
    heading = f"{len(items)} 部作品更新"
    lines = [f"{when}，{heading}", ""]
    blocks = []
    for a in items:
        ep = format_episode(a.latest_episode)
        plats = [(p.name, p.url) for p in a.platforms]
        lines += [f"■ {a.title}", f"  {ep}｜{' / '.join(n for n, _ in plats) or '台灣平台未確認'}", ""]
        blocks.append(render.anime_item(a.title, ep, plats))
    body = '<div style="margin-top:16px">' + "".join(blocks) + "</div>"
    lines += _footer("/anime?view=schedule", "動畫")
    html = render.page(f"追番提醒：{heading}", when, body, _site("/anime?view=schedule"), "動畫")
    return {"to": user.email, "subject": subject, "text": "\n".join(lines), "html": html}


NEWS_LABELS = {"international": "國際新聞摘要", "tech": "科技新聞摘要"}


def compose_news(session: Session, user: User, day: Date, category: str) -> dict | None:
    articles = session.exec(
        select(NewsArticle).where(NewsArticle.date == day, NewsArticle.category == category).order_by(NewsArticle.order)
    ).all()
    if not articles:
        return None
    label = NEWS_LABELS[category]
    when = f"{day.isoformat()}（{WEEKDAYS[day.weekday()]}）"
    lines = [f"{label}｜{when}", ""]
    lines += [f"{a.order}. {a.title}" for a in articles]
    blocks = []
    for a in articles:
        # Summary and a link only: the full article and analysis stay on the site.
        sources = [(src.name, src.url) for src in a.sources]
        summary = a.summary.strip() or a.content.strip().splitlines()[0][:150]
        url = _site(f"/news/{a.id}")
        lines += ["", "━━━━━━━━━━━━━━━━", f"{a.order}. {a.title}", "", summary]
        if url:
            lines += ["", f"閱讀全文與觀點分析：{url}"]
        lines += ["", "來源："] + [f"・{name} {u}" for name, u in sources]
        blocks.append(render.news_article(a.order, a.title, summary, url, sources))
    toc = "".join(
        f'<li style="margin:2px 0">{render.e(a.title)}</li>' for a in articles
    )
    body = f'<ol style="margin:12px 0 0;padding-left:22px;font-size:15px">{toc}</ol>' + "".join(blocks)
    lines += _footer("/news", "新聞")
    html = render.page(label, when, body, _site("/news"), "新聞")
    return {"to": user.email, "subject": f"{label} {day.isoformat()}", "text": "\n".join(lines), "html": html}


def compose_acg(session: Session, user: User, day: Date) -> dict | None:
    """Reminder for tracked ACG items that start or end tomorrow. None if there is nothing."""
    from app.modules.acg.service import KIND_LABELS, START_WORDS, reminders

    items = reminders(session, user.id, day)
    if not items:
        return None
    tomorrow = day + timedelta(days=1)
    when = f"{tomorrow.isoformat()}（{WEEKDAYS[tomorrow.weekday()]}）"
    heading = f"明天有 {len(items)} 項你追蹤的 ACG 新品與活動"
    lines = [heading, when, ""]
    blocks = []
    for item, label in items:
        selling = label == "明天開賣"
        meta = "｜".join(x for x in (
            KIND_LABELS.get(item.kind, ""),
            item.sale_note if selling else "",
            f"{START_WORDS.get(item.kind, '開始')} {item.starts_on.isoformat()}" if selling and item.starts_on else "",
            "日本" if item.region == "jp" else "",
            item.location,
            " / ".join(item.platforms or []),
            f"到 {item.ends_on.isoformat()}" if not selling and item.ends_on and item.ends_on != item.starts_on else "",
        ) if x)
        lines += [f"■ {label}：{item.title}", f"  {meta}"] + ([f"  {item.url}"] if item.url else []) + [""]
        blocks.append(render.acg_item(label, item.title, meta, item.url))
    lines += _footer("/acg", "ACG")
    html = render.page("ACG情報通知", f"{heading}｜{when}", '<div style="margin-top:16px">' + "".join(blocks) + "</div>",
                       _site("/acg"), "ACG")
    return {"to": user.email, "subject": f"ACG情報通知 {tomorrow.isoformat()}", "text": "\n".join(lines), "html": html}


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

    # ACG reminders depend on today's date, not on the latest import.
    today = today_tw()
    for user in session.exec(
        select(User).join(Subscription, Subscription.user_id == User.id).where(Subscription.kind == "acg")
    ).all():
        if is_allowed(session, user.email) and not session.get(NotificationLog, (user.id, "acg", today)):
            msg = compose_acg(session, user, today)
            if msg:
                pending.append((user, "acg", today, msg))

    sent = failed = rejected = 0
    for i in range(0, len(pending), BATCH):
        chunk = pending[i:i + BATCH]
        try:
            results = mailer.send_batch([msg for *_, msg in chunk])
        except mailer.MailerError as e:
            log.error("%s", e)
            failed += len(chunk)
            alerts.error("建立通知信草稿失敗", f"{len(chunk)} 封信沒有建立。\n\n{e}")
            continue
        for (user, kind, day, _), ok in zip(chunk, results):
            if ok:
                session.add(NotificationLog(user_id=user.id, kind=kind, ref_date=day))
                sent += 1
            else:
                failed += 1
                rejected += 1
        session.commit()
    log.info("Notifications sent=%d failed=%d", sent, failed)
    if rejected:
        alerts.error(
            "部分通知信草稿建立失敗",
            f"Apps Script 拒絕了 {rejected} 封（成功 {sent} 封）。可到 Apps Script 的「執行項目」查看原因；之後重試時會再補建。",
        )
    return {"status": "ok", "sent": sent, "failed": failed}


def safe_run() -> dict:
    from app.db import engine

    try:
        with Session(engine) as session:
            return run(session)
    except Exception:
        log.exception("Notification run failed")
        alerts.error("通知流程發生錯誤")
        return {"status": "error", "sent": 0, "failed": 0}
