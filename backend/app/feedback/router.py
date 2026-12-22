"""Users report problems or ideas; each report becomes a "DailyWebsiteFeedback: ..." mail to the site owner."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import Field
from sqlmodel import Session, func, select

from app.auth.deps import current_user
from app.auth.models import User, utcnow
from app.auth.requests import _clean, _send
from app.db import get_session
from app.feedback.models import FeedbackLog
from app.tz import TAIPEI
from app.inputs import InputModel

router = APIRouter(prefix="/api/feedback", tags=["feedback"])

PREFIX = "DailyWebsiteFeedback: "
DAILY_LIMIT = 5
CATEGORIES = {"bug": "問題", "idea": "建議", "other": "其他"}


class FeedbackIn(InputModel):
    category: Literal["bug", "idea", "other"] = "bug"
    message: str = Field(min_length=1, max_length=2000)
    page: str = Field(default="", max_length=200)


@router.post("", status_code=204)
def send_feedback(
    body: FeedbackIn, request: Request, user: User = Depends(current_user), session: Session = Depends(get_session)
):
    message = body.message.strip()
    if not message:
        raise HTTPException(422, "請輸入內容")
    since = utcnow() - timedelta(days=1)
    sent = session.exec(
        select(func.count()).select_from(FeedbackLog).where(FeedbackLog.user_id == user.id, FeedbackLog.created_at >= since)
    ).one()
    if sent >= DAILY_LIMIT:
        raise HTTPException(429, f"24 小時內最多回報 {DAILY_LIMIT} 次，請明天再試")

    label = CATEGORIES[body.category]
    name = _clean(user.name or user.email)
    ok = _send({
        "subject": f"{PREFIX}[{label}] {_clean(message, 40)}",
        "text": "\n".join([
            f"{name} 回報了{label}：",
            "",
            message,
            "",
            "────────",
            f"帳號：{user.email}",
            f"時間：{utcnow().astimezone(TAIPEI):%Y-%m-%d %H:%M:%S}（台灣時間）",
            *([f"頁面：{_clean(body.page, 200)}"] if body.page else []),
            f"瀏覽器：{_clean(request.headers.get('user-agent', ''), 300)}",
        ]),
    })
    if not ok:
        raise HTTPException(502, "送出失敗，請稍後再試")
    session.add(FeedbackLog(user_id=user.id))
    session.commit()
