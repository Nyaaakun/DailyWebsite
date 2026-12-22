import json
import urllib.error
import urllib.request

from app.config import settings


class MailerError(Exception):
    pass


def is_configured() -> bool:
    return bool(settings.apps_script_url and settings.apps_script_secret)


def _safe(msg: dict) -> dict:
    """Subject and recipient become mail headers: keep them on one line (no header injection)."""
    from app.inputs import one_line

    msg = dict(msg)
    for key in ("subject", "to"):
        if msg.get(key):
            msg[key] = one_line(str(msg[key]))[:300]
    return msg


def send_batch(messages: list[dict], timeout: float = 50) -> list[bool]:
    messages = [_safe(m) for m in messages]
    body = json.dumps({"secret": settings.apps_script_secret, "messages": messages}).encode()
    req = urllib.request.Request(
        settings.apps_script_url, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            reply = json.load(res)
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        raise MailerError(f"Apps Script request failed: {e}") from e
    if not reply.get("ok"):
        raise MailerError(f"Apps Script error: {reply.get('error')}")
    results = reply.get("results") or []
    return [bool(r.get("ok")) for r in results] + [False] * (len(messages) - len(results))
