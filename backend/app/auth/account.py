"""A user deleting their own account: every row tied to the user is removed for good."""
from sqlmodel import Session, delete

from app.auth.models import AccessRequest, AllowedEmail, User, UserAnime, UserSession, utcnow
from app.auth.requests import PREFIX, _clean, _send
from app.feedback.models import FeedbackLog
from app.modules.acg.models import AcgTrack
from app.notify.models import NotificationLog, Subscription
from app.tz import TAIPEI


def delete_account(session: Session, user: User) -> None:
    """Delete the user, their sessions, tracking, ratings, subscriptions, mail log and allowlist entry.

    Logging in again later starts a new access request, like an unknown account.
    """
    uid, email, name = user.id, user.email.lower(), _clean(user.name or user.email)
    for model in (UserSession, UserAnime, AcgTrack, Subscription, NotificationLog, FeedbackLog):
        session.exec(delete(model).where(model.user_id == uid))
    session.exec(delete(AllowedEmail).where(AllowedEmail.email == email))
    session.exec(delete(AccessRequest).where(AccessRequest.email == email))
    session.exec(delete(User).where(User.id == uid))
    session.commit()

    _send({
        "subject": f"{PREFIX}帳號已刪除：{name}",
        "text": "\n".join([
            "有使用者自己刪除了 Daily 帳號。",
            "",
            f"名稱：{name}",
            f"帳號：{email}",
            f"時間：{utcnow().astimezone(TAIPEI):%Y-%m-%d %H:%M:%S}（台灣時間）",
            "",
            "追蹤、評分、訂閱和登入紀錄都已刪除，這個 email 也已從允許名單移除。",
            "對方之後再登入會重新送出使用申請。",
        ]),
    })

