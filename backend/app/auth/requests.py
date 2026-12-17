"""Access requests: unknown accounts ask to join, an admin approves or rejects.

Mails go through the same Apps Script draft program as alerts, with the subject
prefix "DailyWebsiteNotification: ". Admin mails carry no "to" (Apps Script uses
ALERT_TO); the approval mail goes to the requester.
"""
import logging

from sqlmodel import Session, func, select

from app.auth.models import AccessRequest, AllowedEmail, utcnow
from app.config import settings
from app.notify import mailer
from app.tz import TAIPEI

log = logging.getLogger("access_request")

PREFIX = "DailyWebsiteNotification: "
MAX_PENDING = 30  # stop accepting (and mailing) new requests beyond this


def _clean(s: str, limit: int = 60) -> str:
    return " ".join(str(s or "").split())[:limit]


def _send(msg: dict) -> bool:
    if not mailer.is_configured():
        log.warning("Notification not mailed: APPS_SCRIPT_URL / APPS_SCRIPT_SECRET not set")
        return False
    try:
        ok = mailer.send_batch([msg], timeout=20)[0]
    except mailer.MailerError:
        log.exception("Notification draft failed: %s", msg["subject"])
        return False
    if not ok:
        log.error("Notification draft rejected: %s", msg["subject"])
    return ok


def record(session: Session, claims: dict, ip: str) -> str:
    """Called when a non-allowed account logs in. Returns pending | rejected | full."""
    email = claims["email"].lower()
    now = utcnow()
    row = session.get(AccessRequest, email)
    if row:
        row.attempts += 1
        row.last_attempt_at = now
        session.commit()
        return row.status

    pending = session.exec(select(func.count()).select_from(AccessRequest).where(AccessRequest.status == "pending")).one()
    if pending >= MAX_PENDING:
        return "full"

    name = _clean(claims.get("name") or email)
    session.add(AccessRequest(email=email, name=name, picture=claims.get("picture"), ip=ip))
    session.commit()

    admin_url = f"{settings.public_url}/admin" if settings.public_url else "網站的管理頁"
    _send({
        "subject": f"{PREFIX}新的使用申請：{name}",
        "text": "\n".join([
            "有人用 Google 帳號申請使用 Daily。",
            "",
            f"名稱：{name}",
            f"帳號：{email}",
            f"時間：{now.astimezone(TAIPEI):%Y-%m-%d %H:%M:%S}（台灣時間）",
            f"來源 IP：{ip}",
            "",
            f"到管理頁核准或拒絕：{admin_url}",
        ]),
    })
    return "pending"


def pending(session: Session) -> list[AccessRequest]:
    return list(session.exec(
        select(AccessRequest).where(AccessRequest.status == "pending").order_by(AccessRequest.created_at)
    ).all())


def approve(session: Session, row: AccessRequest, by: str) -> bool:
    """Adds the account to the allow list and mails the requester. Returns whether the mail was created."""
    email, name = row.email, row.name
    if not session.get(AllowedEmail, email):
        session.add(AllowedEmail(email=email, added_by=by))
    session.delete(row)
    session.commit()

    login = f"{settings.public_url}/login" if settings.public_url else "Daily 網站"
    return _send({
        "to": email,
        "subject": f"{PREFIX}你的 Daily 帳號已開通",
        "text": "\n".join([
            f"{name} 你好：",
            "",
            "你申請的 Daily 帳號已經開通，現在可以用這個 Google 帳號登入。",
            "",
            f"登入：{login}",
            "",
            "登入後可以在新聞頁、動畫頁訂閱每日 email。",
        ]),
    })


def reject(session: Session, row: AccessRequest) -> None:
    row.status = "rejected"
    session.commit()


def forget(session: Session, email: str) -> None:
    """Drop any request for this email (e.g. it was added to the allow list by hand)."""
    row = session.get(AccessRequest, email)
    if row:
        session.delete(row)
