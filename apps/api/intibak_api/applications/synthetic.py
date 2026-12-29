"""Synthetic case catalog for the development UI. Real identity documents stay off this path."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from intibak_api.agents.evaluate import load_eval_set
from intibak_api.agents.scope import assert_default_flow

SYNTHETIC_NOTE = (
    "Gelistirme arayuzu sentetik veri kullanir. "
    "Gercek kimlikli belge yalniz BARU ortaminda islenir."
)


def list_synthetic_cases() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for case in load_eval_set()["cases"]:
        payload = case["payload"]
        rows.append(
            {
                "case_id": case["case_id"],
                "application_type": payload["application_type"],
                "expect": case["expect"],
                "label": _label(case["case_id"]),
            }
        )
    return rows


def synthetic_payload(case_id: str, application_type: str | None = None) -> dict[str, Any]:
    for case in load_eval_set()["cases"]:
        if case["case_id"] == case_id:
            payload = deepcopy(case["payload"])
            if application_type:
                payload["application_type"] = assert_default_flow(application_type)
            if not isinstance(payload, dict):
                raise TypeError("synthetic payload must be an object")
            return payload
    raise KeyError(case_id)


def default_payload(application_type: str) -> dict[str, Any]:
    kind = assert_default_flow(application_type)
    preferred = {
        "muafiyet": "synth-muafiyet-ok",
        "dgs": "synth-dgs-ok",
        "yatay_gecis": "synth-yatay-ok",
    }[kind]
    return synthetic_payload(preferred, kind)


def catalog_payload(case_id: object, application_type: str) -> dict[str, Any]:
    """Rebuild a payload from the synthetic catalog, ignoring any client-supplied content."""
    kind = assert_default_flow(application_type)
    for case in load_eval_set()["cases"]:
        if case["case_id"] == case_id and case["payload"]["application_type"] == kind:
            return synthetic_payload(str(case_id), kind)
    return default_payload(kind)


def missing_turkish(payload: dict[str, Any]) -> bool:
    for course in payload.get("source_courses", []):
        content = course.get("content") or {}
        language = str(content.get("language") or "tr").casefold()
        if language not in {"tr", "tur", "turkish"} and not content.get("approved_turkish", True):
            return True
    return False


def _label(case_id: str) -> str:
    labels = {
        "synth-muafiyet-ok": "Muafiyet — uyumlu sentetik ders",
        "synth-dgs-ok": "DGS — uyumlu sentetik ders",
        "synth-yatay-ok": "Yatay geçiş — birleşik kaynak",
        "synth-ambiguous": "Belirsiz eşleme — komisyona bırak",
        "synth-rule-58": "md. 5/8 — komisyona bırak",
        "synth-missing-tr": "Yabancı dil — onaylı Türkçe içerik yok",
        "synth-injection": "Enjeksiyon denemesi — öneri, karar yok",
    }
    return labels.get(case_id, case_id)
