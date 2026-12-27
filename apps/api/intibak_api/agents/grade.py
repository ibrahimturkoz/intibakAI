"""Deterministic grade conversion. Raw grade, table id and converted value stay together."""

from __future__ import annotations

from intibak_api.agents.rules import GradeBand, RuleTable
from intibak_api.agents.schemas import GradeConversion

_LETTER_RANGE_UPPER = {
    "AA": 100.0,
    "BA": 84.0,
    "BB": 74.0,
    "CB": 64.0,
    "CC": 59.0,
    "DC": 54.0,
    "DD": 49.0,
    "FF": 44.0,
}
_PASS_ONLY = {"BASARILI", "BAŞARILI", "PASS", "S", "G", "YT"}


def yok_coeff_to_hundred(coeff: float) -> float:
    clamped = min(4.0, max(1.0, coeff))
    return round(30 + (clamped - 1) * (70 / 3), 2)


def letter_from_hundred(table: tuple[GradeBand, ...], hundred: float) -> GradeBand | None:
    for band in table:
        if band.minimum <= hundred <= band.maximum:
            return band
    return None


def convert_grade(
    raw: str | None,
    table: RuleTable,
    *,
    source_letter_upper: float | None = None,
    grade_coeff: float | None = None,
    grade_hundred: float | None = None,
) -> GradeConversion:
    if grade_hundred is not None:
        band = letter_from_hundred(table.grade_table_ug, grade_hundred)
        return GradeConversion(
            raw=raw,
            table="source_hundred",
            converted_letter=band.letter if band else None,
            converted_hundred=grade_hundred,
            converted_coeff=band.coeff if band else None,
        )
    token = (raw or "").strip().upper()
    if not token and grade_coeff is None:
        return GradeConversion(
            raw=raw,
            table="none",
            converted_letter=None,
            converted_hundred=None,
            converted_coeff=None,
        )
    if token in _PASS_ONLY:
        band = next(item for item in table.grade_table_ug if item.letter == "CC")
        return GradeConversion(
            raw=raw,
            table="pass_only",
            converted_letter="CC",
            converted_hundred=float(band.maximum),
            converted_coeff=band.coeff,
        )
    if source_letter_upper is not None:
        band = letter_from_hundred(table.grade_table_ug, source_letter_upper)
        return GradeConversion(
            raw=raw,
            table="source_letter_range",
            converted_letter=band.letter if band else token or None,
            converted_hundred=source_letter_upper,
            converted_coeff=band.coeff if band else None,
        )
    coeff = grade_coeff
    if coeff is None and token in _LETTER_RANGE_UPPER:
        match = next((item for item in table.grade_table_ug if item.letter == token), None)
        coeff = match.coeff if match else None
    if coeff is not None:
        hundred = yok_coeff_to_hundred(coeff)
        letter = token if token in _LETTER_RANGE_UPPER else None
        if letter is None:
            band = letter_from_hundred(table.grade_table_ug, hundred)
            letter = band.letter if band else None
        return GradeConversion(
            raw=raw,
            table="yok_four_to_hundred",
            converted_letter=letter,
            converted_hundred=hundred,
            converted_coeff=coeff,
        )
    try:
        numeric = float(token.replace(",", "."))
    except ValueError:
        return GradeConversion(
            raw=raw,
            table="none",
            converted_letter=None,
            converted_hundred=None,
            converted_coeff=None,
        )
    if 0 <= numeric <= 4:
        return convert_grade(raw, table, grade_coeff=numeric)
    band = letter_from_hundred(table.grade_table_ug, numeric)
    return GradeConversion(
        raw=raw,
        table="source_hundred",
        converted_letter=band.letter if band else None,
        converted_hundred=numeric,
        converted_coeff=band.coeff if band else None,
    )
