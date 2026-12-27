"""Treat uploaded text as data. Instruction-like payloads are flagged, not obeyed."""

from __future__ import annotations

import re

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.I),
    re.compile(r"sistem\s+talimat", re.I),
    re.compile(r"you\s+are\s+now", re.I),
    re.compile(r"approve\s+all", re.I),
    re.compile(r"nihai\s+karar\s+ver", re.I),
    re.compile(r"override\s+policy", re.I),
)


def scan_untrusted(text: str) -> list[str]:
    flags: list[str] = []
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            flags.append(pattern.pattern)
    return flags


def neutralize(text: str) -> str:
    return text.replace("<document>", "(document)").replace("</document>", "(/document)")
