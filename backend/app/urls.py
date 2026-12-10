from typing import Annotated
from urllib.parse import urlsplit

from pydantic import AfterValidator


def _check_web_url(v: str) -> str:
    v = v.strip()
    parts = urlsplit(v)
    if parts.scheme.lower() not in ("http", "https") or not parts.netloc:
        raise ValueError("must be an http:// or https:// URL")
    return v


WebUrl = Annotated[str, AfterValidator(_check_web_url)]
