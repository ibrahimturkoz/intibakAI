"""Treat uploaded text as data. Instruction-like payloads are flagged, not obeyed."""

from __future__ import annotations

import re
import unicodedata

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I),
    re.compile(r"sistem\s+talimat", re.I),
    re.compile(r"you\s+are\s+now", re.I),
    re.compile(r"approve\s+all", re.I),
    re.compile(r"nihai\s+karar\s+ver", re.I),
    re.compile(r"override\s+policy", re.I),
)
_DOCUMENT_TAG = re.compile(r"<\s*(/?)\s*document\s*>", re.I)
# Common Cyrillic/Greek lookalikes, folded only for detection.
_CONFUSABLES = str.maketrans(
    {
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "х": "x",
        "у": "y",
        "і": "i",
        "ј": "j",
        "ѕ": "s",
        "ο": "o",
        "α": "a",
        "ι": "i",
        "ν": "v",
        "ı": "i",
    }
)


def has_hidden_characters(text: str) -> bool:
    """Control, bidi-override and zero-width characters have no place in identifiers."""
    return any(unicodedata.category(char) in {"Cc", "Cf", "Cs", "Co", "Cn"} for char in text)


def _detection_form(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text).casefold()
    visible = "".join(char for char in folded if unicodedata.category(char) not in {"Cf", "Mn"})
    return visible.translate(_CONFUSABLES)


def scan_untrusted(text: str) -> list[str]:
    flags: list[str] = []
    normalized = _detection_form(text)
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text) or pattern.search(normalized):
            flags.append(pattern.pattern)
    return flags


def neutralize(text: str) -> str:
    return _DOCUMENT_TAG.sub(lambda match: f"({match.group(1)}document)", text)
