from fastapi import Request
from fastapi.responses import JSONResponse
from sqlmodel import Session
from starlette.concurrency import run_in_threadpool

from app.auth import service as auth
from app.auth.deps import SESSION_COOKIE
from app.auth.models import User
from app.maintenance import service

# Still reachable in maintenance mode: login/logout/me, and the switch itself.
EXEMPT = ("/api/auth/", "/api/maintenance", "/api/admin/maintenance")


def _is_admin(token: str | None) -> bool:
    if not token:
        return False
    from app.db import engine

    try:
        with Session(engine) as session:
            s = auth.find_session(session, token)
            user = session.get(User, s.user_id) if s else None
            return bool(user and auth.is_admin(user))
    except Exception:
        return False


async def maintenance_gate(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and not path.startswith(EXEMPT):
        state = await run_in_threadpool(service.current)
        if state.on and not await run_in_threadpool(_is_admin, request.cookies.get(SESSION_COOKIE)):
            return JSONResponse(
                {"detail": "maintenance", "reason": state.reason},
                status_code=503,
                headers={"Retry-After": "300"},
            )
    return await call_next(request)
