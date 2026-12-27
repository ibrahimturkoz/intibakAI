"""Syllabus chunking: section-aware (week / topic / learning outcome) with metadata.

Strategy (CHUNKER_VERSION is stored in every payload so a change forces re-indexing):
- Headings split the text into sections (outcomes, weekly plan, objective, ...).
- Weekly plan: one chunk per week ("Hafta 3: ...").
- Learning outcomes: bullets grouped up to the token budget.
- Other sections: paragraph packing with a token budget and a small overlap.
- Every chunk is prefixed with "course code - name | section" so it stays
  meaningful alone, and carries filter metadata (institution, department, year, lang).
"""

import hashlib
import re
from dataclasses import dataclass, field
from typing import Literal

CHUNKER_VERSION = "syllabus-chunker-v1"

SectionType = Literal["objective", "outcome", "week", "assessment", "resources", "other"]

_HEADINGS: list[tuple[SectionType, re.Pattern[str]]] = [
    (
        "outcome",
        re.compile(r"^(ders[iin]*\s+)?(öğrenme\s+)?(kazanım|çıktı|learning\s+outcomes?)", re.I),
    ),
    (
        "objective",
        re.compile(r"^(dersin\s+)?(amac|içeri[kğ]|course\s+(objective|content|description))", re.I),
    ),
    ("week", re.compile(r"^(haftalık|ders\s+plan|weekly|course\s+schedule)", re.I)),
    ("assessment", re.compile(r"^(değerlendirme|ölçme|assessment|grading)", re.I)),
    ("resources", re.compile(r"^(kaynak|ders\s+kitab|references|textbook)", re.I)),
]
_WEEK_RE = re.compile(
    r"^\s*(?:(\d{1,2})\s*[.)-]?\s*hafta|hafta\s*(\d{1,2})|week\s*(\d{1,2}))\b[\s:.\-–]*", re.I
)
_BULLET_RE = re.compile(r"^\s*(?:[-•*·]|\d{1,2}[.)]|[a-z][.)])\s+", re.I)


@dataclass(frozen=True)
class SyllabusMeta:
    document_id: str
    institution_id: str
    department_id: str
    year: int
    lang: str  # "tr" | "en"
    course_code: str
    course_name: str


@dataclass(frozen=True)
class Chunk:
    text: str
    section: SectionType
    week: int | None
    index: int
    content_hash: str
    payload: dict[str, object] = field(default_factory=dict)


def count_tokens(text: str) -> int:
    """Cheap model-agnostic estimate (~1.3 tokens per word for Turkish)."""
    return int(len(text.split()) * 1.3) + 1


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _detect_heading(line: str) -> SectionType | None:
    stripped = line.strip().rstrip(":").strip()
    if not stripped or len(stripped) > 80 or _WEEK_RE.match(stripped):
        return None
    for section, pattern in _HEADINGS:
        if pattern.match(stripped):
            return section
    return None


def _split_sections(text: str) -> list[tuple[SectionType, list[str]]]:
    sections: list[tuple[SectionType, list[str]]] = [("other", [])]
    for line in text.splitlines():
        heading = _detect_heading(line)
        if heading is not None:
            sections.append((heading, []))
        elif line.strip():
            sections[-1][1].append(line.strip())
    return [(s, lines) for s, lines in sections if lines]


def _pack(units: list[str], max_tokens: int, overlap_ratio: float) -> list[str]:
    """Greedy pack of units into windows; the tail of a window is repeated as overlap."""
    windows: list[list[str]] = []
    current: list[str] = []
    size = 0
    for unit in units:
        unit_tokens = count_tokens(unit)
        if current and size + unit_tokens > max_tokens:
            windows.append(current)
            overlap: list[str] = []
            budget = max_tokens * overlap_ratio
            for prev in reversed(current):
                if count_tokens(prev) > budget:
                    break
                overlap.insert(0, prev)
                budget -= count_tokens(prev)
            current = overlap
            size = sum(count_tokens(u) for u in current)
        current.append(unit)
        size += unit_tokens
    if current:
        windows.append(current)
    return ["\n".join(w) for w in windows]


def _split_long_unit(unit: str, max_tokens: int) -> list[str]:
    words = unit.split()
    step = max(1, int(max_tokens / 1.3) - 1)
    return [" ".join(words[i : i + step]) for i in range(0, len(words), step)]


def _units(lines: list[str], max_tokens: int, bullets_only: bool) -> list[str]:
    units: list[str] = []
    for line in lines:
        if bullets_only and _BULLET_RE.match(line):
            units.append(line)
        elif units and not _BULLET_RE.match(line) and bullets_only:
            units[-1] += " " + line  # continuation of a wrapped bullet
        else:
            units.append(line)
    out: list[str] = []
    for unit in units:
        out.extend(
            _split_long_unit(unit, max_tokens) if count_tokens(unit) > max_tokens else [unit]
        )
    return out


def _weeks(lines: list[str]) -> list[tuple[int | None, str]]:
    weeks: list[tuple[int | None, list[str]]] = []
    for line in lines:
        match = _WEEK_RE.match(line)
        if match:
            number = int(next(g for g in match.groups() if g))
            weeks.append((number, [line[match.end() :].strip() or line.strip()]))
        elif weeks:
            weeks[-1][1].append(line)
        else:
            weeks.append((None, [line]))
    return [(n, " ".join(parts).strip()) for n, parts in weeks]


def chunk_syllabus(
    text: str,
    meta: SyllabusMeta,
    *,
    max_tokens: int = 400,
    overlap_ratio: float = 0.15,
) -> list[Chunk]:
    """Split syllabus text into metadata-rich chunks. Deterministic for a given input."""
    prefix_base = f"{meta.course_code} - {meta.course_name}"
    raw: list[tuple[SectionType, int | None, str]] = []
    for section, lines in _split_sections(text):
        if section == "week":
            raw.extend((section, n, body) for n, body in _weeks(lines) if body)
            continue
        units = _units(lines, max_tokens, bullets_only=section == "outcome")
        for window in _pack(units, max_tokens, overlap_ratio if section != "outcome" else 0.0):
            raw.append((section, None, window))

    chunks: list[Chunk] = []
    for section, week, body in raw:
        label = f"Hafta {week}" if week is not None else section
        full = f"{prefix_base} | {label}\n{body}"
        index = len(chunks)
        chunks.append(
            Chunk(
                text=full,
                section=section,
                week=week,
                index=index,
                content_hash=_hash(full),
                payload={
                    "document_id": meta.document_id,
                    "institution_id": meta.institution_id,
                    "department_id": meta.department_id,
                    "year": meta.year,
                    "lang": meta.lang,
                    "course_code": meta.course_code,
                    "course_name": meta.course_name,
                    "section": section,
                    "week": week,
                    "chunk_index": index,
                    "chunker_version": CHUNKER_VERSION,
                },
            )
        )
    return chunks
