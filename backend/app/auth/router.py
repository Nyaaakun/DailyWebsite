import secrets

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlmodel import Session

from app.auth import account, requests as access_requests, service
from app.auth.deps import SESSION_COOKIE, current_user, is_https, set_session_cookie
from app.auth.models import User
from app.config import settings
from app.db import get_session
from app.inputs import InputModel

router = APIRouter(prefix="/api/auth", tags=["auth"])

STATE_COOKIE = "daily_oauth_state"


class UserOut(BaseModel):
    email: str
    name: str
    picture: str | None
    is_admin: bool


def _base_url(request: Request) -> str:
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{scheme}://{host}"


def _redirect_uri(request: Request) -> str:
    return f"{_base_url(request)}/api/auth/callback"


def _safe_next(path: str | None) -> str:
    if not path or not path.startswith("/") or path.startswith("//") or path.startswith("/\\"):
        return "/"
    return path


LOGIN_ALERTS = {
    "config": "Google 登入沒有設定（缺少 GOOGLE_CLIENT_ID 或 GOOGLE_CLIENT_SECRET）",
    "state": "登入驗證失敗（state 不符或已過期）",
    "google": "Google 登入驗證失敗",
    "forbidden": "未授權的帳號嘗試登入",
}


def _to_login(error: str, request: Request | None = None, detail: str = "") -> RedirectResponse:
    if error in LOGIN_ALERTS:
        from app.alerts import service as alerts
        from app.monitor import client_ip

        where = f"來源 IP：{client_ip(request)}\n" if request else ""
        alerts.warning(LOGIN_ALERTS[error], where + detail)
    res = RedirectResponse(f"/login?error={error}", status_code=303)
    res.delete_cookie(STATE_COOKIE, path="/api/auth")
    return res


@router.get("/login")
def login(request: Request, next: str | None = Query(None)):
    if not settings.google_client_id or not settings.google_client_secret:
        return _to_login("config", request)
    state = secrets.token_urlsafe(24)
    res = RedirectResponse(service.auth_url(_redirect_uri(request), state), status_code=303)
    res.set_cookie(
        STATE_COOKIE,
        f"{state}|{_safe_next(next)}",
        max_age=600,
        httponly=True,
        secure=is_https(request),
        samesite="lax",
        path="/api/auth",
    )
    return res


@router.get("/callback")
def callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    session: Session = Depends(get_session),
):
    saved_state, _, next_path = (request.cookies.get(STATE_COOKIE) or "").partition("|")
    if error:
        return _to_login("cancelled")
    if not code or not state or not saved_state or not secrets.compare_digest(state, saved_state):
        return _to_login("state", request, "通常是登入頁開太久或按了兩次登入；短時間大量出現才需要注意。")
    try:
        claims = service.exchange_code(code, _redirect_uri(request))
    except service.AuthError as e:
        return _to_login(e.code, request, f"錯誤代碼：{e.code}")
    if not service.is_allowed(session, claims["email"]):
        from app.monitor import client_ip

        status = access_requests.record(session, claims, client_ip(request))
        if status == "pending":
            return _to_login("pending")
        reason = "申請已被拒絕" if status == "rejected" else f"待審核申請已達上限 {access_requests.MAX_PENDING} 筆，不再接受新申請"
        return _to_login("forbidden", request, f"帳號：{claims['email']}\n{reason}。")

    user = service.upsert_user(session, claims)
    token = service.create_session(session, user)
    res = RedirectResponse(_safe_next(next_path), status_code=303)
    res.delete_cookie(STATE_COOKIE, path="/api/auth")
    set_session_cookie(res, request, token)
    return res


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return UserOut(email=user.email, name=user.name, picture=user.picture, is_admin=service.is_admin(user))


@router.post("/logout", status_code=204)
def logout(request: Request, session: Session = Depends(get_session)):
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        service.delete_session(session, token)
    res = Response(status_code=204)
    res.delete_cookie(SESSION_COOKIE, path="/")
    return res


class DeleteAccountIn(InputModel):
    confirm: str = Field(max_length=20)


@router.delete("/account", status_code=204)
def delete_account(body: DeleteAccountIn, user: User = Depends(current_user), session: Session = Depends(get_session)):
    """Permanently delete the signed-in user's account and data."""
    if body.confirm.strip() != "刪除":
        raise HTTPException(400, "請輸入「刪除」確認")
    if service.is_admin(user):
        raise HTTPException(400, "管理者帳號不能在這裡刪除")
    account.delete_account(session, user)
    res = Response(status_code=204)
    res.delete_cookie(SESSION_COOKIE, path="/")
    return res
