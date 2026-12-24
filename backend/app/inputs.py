"""Shared cleanup for everything that comes in through the API.

SQL is always parameterized (SQLModel) and the UI/mail escape output, so this layer
removes characters that have no business in text and can cause trouble further on:

- NUL and other control characters (Postgres rejects NUL; others garble mail and logs).
  Newlines and tabs are kept; CR / CRLF become LF.
- Unicode bidi overrides (U+202A–202E, U+2066–2069), which can make text or a link
  display differently from what it really is.
"""
import re
from typing import Any

from pydantic import BaseModel, model_validator

_BAD = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f‪-‮⁦-⁩]")


def clean_text(s: str) -> str:
    return _BAD.sub("", s.replace("\r\n", "\n").replace("\r", "\n"))


def one_line(s: str) -> str:
    """For values that end up in a single line, such as a mail subject or header."""
    return " ".join(clean_text(s).split())


def _clean(v: Any) -> Any:
    if isinstance(v, str):
        return clean_text(v)
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    return v


class InputModel(BaseModel):
    """Base for request bodies: every string inside is cleaned before validation."""

    @model_validator(mode="before")
    @classmethod
    def _clean_inputs(cls, data: Any) -> Any:
        return _clean(data)


# The address, and a label in front of it such as "官網：".
_URL = re.compile(
    r"(?:(?:官方網站|官網|網址|網站|連結|詳見|詳情|來源|url)\s*[:：]?\s*)?"
    r"(?:https?://|www\.)[^\s<>\"'「」『』（）()【】，。、；！？]+",
    re.IGNORECASE,
)
_EMPTY_BRACKETS = re.compile(r"[（(【「『]\s*[）)】」』]")
_SPACE_BEFORE_PUNCT = re.compile(r"[ \t]+([，。、；：！？）」』】])")
_SPACE_AFTER_PUNCT = re.compile(r"([，。、；：！？（「『【])[ \t]+")


def strip_urls(s: str) -> str:
    """Remove web addresses from prose (e.g. a synopsis), plus labels, brackets or spacing they leave behind."""
    s = _SPACE_BEFORE_PUNCT.sub(r"\1", _EMPTY_BRACKETS.sub("", _URL.sub("", s)))
    s = _SPACE_AFTER_PUNCT.sub(r"\1", s)
    return "\n".join(re.sub(r"[ \t]{2,}", " ", line).strip() for line in s.split("\n")).strip()
