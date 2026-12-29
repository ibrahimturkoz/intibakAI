"""Report wording guards: no unmeasured metrics and no AI-as-decision language."""

from __future__ import annotations

import re

FORBIDDEN_PHRASES = (
    "iş yükü sıfır",
    "is yuku sifir",
    "iş yükü sıfıra",
    "nihai karar yapay zeka",
    "ai karar verdi",
    "yapay zeka karar verdi",
)
UNMEASURED_CLAIM = re.compile(
    r"(%\s*99([.,]\d+)?)|(%\s*95\s*daha)|(<\s*3\s*dk)|(daha hızlı)",
    re.IGNORECASE,
)
PENDING_METRIC = "ölçülecek"
ADVISORY_NOTICE = "AI yalnız öneri üretir, nihai karar komisyonundur"
DEMO_MARK = "DEMO - Sentetik veriyle hazırlanmıştır, resmi belge değildir."


def assert_safe_report_text(text: str) -> None:
    folded = text.casefold()
    for phrase in FORBIDDEN_PHRASES:
        if phrase in folded:
            raise ValueError(f"forbidden report language: {phrase}")
    if UNMEASURED_CLAIM.search(text):
        raise ValueError("unmeasured metric claim is not allowed in reports")
