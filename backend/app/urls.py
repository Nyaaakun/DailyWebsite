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


def _to_https(v: str) -> str:
    """Accept http/https, store as https (plain http links are upgraded)."""
    v = _check_web_url(v)
    parts = urlsplit(v)
    if parts.username or parts.password:
        raise ValueError("URL must not contain a username or password")
    return "https" + v[len(parts.scheme):] if parts.scheme.lower() == "http" else v


HttpsUrl = Annotated[str, AfterValidator(_to_https)]

IMAGE_EXTS_BLOCKED = (".svg", ".svgz", ".html", ".htm", ".js", ".exe", ".zip")


def check_image_url(v: str) -> str:
    v = _check_web_url(v)
    parts = urlsplit(v)
    if parts.scheme.lower() != "https":
        raise ValueError("image must be an https:// URL")
    if len(v) > 1000:
        raise ValueError("image URL is too long")
    if parts.path.lower().endswith(IMAGE_EXTS_BLOCKED):
        raise ValueError("image must be a raster image (jpg / png / webp / gif / avif), not svg or other files")
    return v


ImageUrl = Annotated[str, AfterValidator(check_image_url)]
