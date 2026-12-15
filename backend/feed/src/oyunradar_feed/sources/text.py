"""Kullanıcı metinlerini gösterime hazırlar."""

from __future__ import annotations

import html
import re

MAX_TEXT_LENGTH = 500

_MARKUP = re.compile(r"\[/?[a-zA-Z0-9*]+(?:=[^\]]*)?\]|<[^>]+>")
_WHITESPACE = re.compile(r"\s+")


def clean_text(text: str, limit: int = MAX_TEXT_LENGTH) -> str:
    """BBCode/HTML etiketlerini ve fazla boşlukları temizler, uzun metni kısaltır."""
    cleaned = _WHITESPACE.sub(" ", _MARKUP.sub(" ", html.unescape(text))).strip()
    if len(cleaned) > limit:
        cleaned = cleaned[: limit - 1].rstrip() + "…"
    return cleaned
