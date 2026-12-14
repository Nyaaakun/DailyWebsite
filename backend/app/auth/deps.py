from fastapi import Depends, HTTPException, Request, Response
from sqlmodel import Session

from app.auth import service
from app.auth.models import User
from app.config import settings
from app.db import get_session

SESSION_COOKIE = "daily_session"


def is_https(request: Request) -> bool:
    return request.headers.get("x-forwarded-proto", request.url.scheme) == "https"


def set_session_cookie(response: Response, request: Request, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=settings.session_days * 86400,
        httponly=True,
        secure=is_https(request),
        samesite="lax",
        path="/",
    )


def current_user(request: Request, response: Response, session: Session = Depends(get_session)) -> User:
    token = request.cookies.get(SESSION_COOKIE)
    s = service.find_session(session, token) if token else None
    user = session.get(User, s.user_id) if s else None
    if not user or not service.is_allowed(session, user.email):
        raise HTTPException(401, "Not signed in")
    if service.renew_if_needed(session, s):
        set_session_cookie(response, request, token)
    return user


def require_admin(user: User = Depends(current_user)) -> User:
    if not service.is_admin(user):
        raise HTTPException(403, "Admin only")
    return user
