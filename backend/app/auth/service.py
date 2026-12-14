import base64
import hashlib
import json
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import timedelta

from sqlmodel import Session, delete, select

from app.auth.models import AllowedEmail, User, UserSession, as_utc, utcnow
from app.config import settings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_ISSUERS = {"accounts.google.com", "https://accounts.google.com"}


class AuthError(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def auth_url(redirect_uri: str, state: str) -> str:
    params = {
        "client_id": settings.google_client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}"


def exchange_code(code: str, redirect_uri: str) -> dict:
    body = urllib.parse.urlencode({
        "code": code,
        "client_id": settings.google_client_id,
        "client_secret": settings.google_client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode()
    req = urllib.request.Request(GOOGLE_TOKEN_URL, data=body, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as res:
            token = json.load(res)
    except (urllib.error.URLError, ValueError) as e:
        raise AuthError("google") from e

    try:
        payload_b64 = token["id_token"].split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(payload_b64 + "=" * (-len(payload_b64) % 4)))
    except (KeyError, IndexError, ValueError) as e:
        raise AuthError("google") from e

    if (
        claims.get("aud") != settings.google_client_id
        or claims.get("iss") not in GOOGLE_ISSUERS
        or claims.get("exp", 0) < time.time()
        or not claims.get("email_verified")
    ):
        raise AuthError("google")
    return claims


def is_admin(user: User) -> bool:
    return bool(user.is_admin)


def is_allowed(session: Session, email: str) -> bool:
    email = email.lower()
    if session.get(AllowedEmail, email) is not None:
        return True
    return session.exec(select(User.id).where(User.email == email, User.is_admin == True)).first() is not None  # noqa: E712


def upsert_user(session: Session, claims: dict) -> User:
    email = claims["email"].lower()
    user = session.exec(select(User).where(User.email == email)).first()
    if user is None:
        user = User(email=email)
        session.add(user)
    user.name = claims.get("name") or email
    user.picture = claims.get("picture")
    user.last_login_at = utcnow()
    session.commit()
    session.refresh(user)
    return user



def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(session: Session, user: User) -> str:
    token = secrets.token_urlsafe(32)
    session.exec(delete(UserSession).where(UserSession.expires_at < utcnow()))
    session.add(UserSession(
        token_hash=_hash(token),
        user_id=user.id,
        expires_at=utcnow() + timedelta(days=settings.session_days),
    ))
    session.commit()
    return token


def find_session(session: Session, token: str) -> UserSession | None:
    s = session.exec(select(UserSession).where(UserSession.token_hash == _hash(token))).first()
    if not s or as_utc(s.expires_at) < utcnow():
        return None
    return s


def renew_if_needed(session: Session, s: UserSession) -> bool:
    if as_utc(s.expires_at) - utcnow() > timedelta(days=settings.session_days / 2):
        return False
    s.expires_at = utcnow() + timedelta(days=settings.session_days)
    session.commit()
    return True


def delete_session(session: Session, token: str) -> None:
    session.exec(delete(UserSession).where(UserSession.token_hash == _hash(token)))
    session.commit()
