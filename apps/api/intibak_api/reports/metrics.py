"""Measurement appendix. Unmeasured rows stay 'ölçülecek'; the metric list is not shortened."""

from __future__ import annotations

from typing import Any

# Keep in lockstep with docs/urun/basari-metrikleri.md. Do not drop rows.
METRIC_ROWS: tuple[dict[str, str], ...] = (
    {
        "id": "ocr_cer",
        "name": "OCR karakter hata oranı (CER)",
        "synthetic": "ölçülecek",
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "ocr_fields",
        "name": "OCR alan doğruluğu",
        "synthetic": (
            "Sentetik metin katmanı: n=5 belge, n=18 ders; her alan 18/18. "
            "Pilot yerine geçmez. Taranmış OCR: ölçülecek"
        ),
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "match_f1",
        "name": "Ders eşleme F1",
        "synthetic": "ölçülecek",
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "suggestion_decision",
        "name": "Öneri–karar uyumu",
        "synthetic": "ölçülecek",
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "rule_violation",
        "name": "Kural ihlali",
        "synthetic": (
            "Sentetik eval kapısı: ihlal sayısı 0 (kural sürümü 1.0.1). Doğruluk yüzdesi yazılmaz"
        ),
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "human_change",
        "name": "İnsan değiştirme oranı",
        "synthetic": "ölçülecek",
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "processing_time",
        "name": "İşlem süresi",
        "synthetic": "ölçülecek",
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "commission_time",
        "name": "Komisyon süresi",
        "synthetic": "ölçülecek",
        "real": "gerçek ölçüm bekliyor",
    },
    {
        "id": "usability",
        "name": "Kullanılabilirlik",
        "synthetic": "ölçülecek",
        "real": "gerçek ölçüm bekliyor",
    },
)


def measurement_appendix() -> dict[str, Any]:
    return {
        "title": "Ölçüm eki",
        "note": (
            "Sentetik sonuçlar pilot ölçümü değildir. Md. 49 boş; "
            "docs/urun/basari-metrikleri.md listesi kısaltılmaz. "
            "Gerçek 10–20 örnek gelince aynı şablonla ikinci ölçüm eklenir (Faz 11)."
        ),
        "rows": [dict(row) for row in METRIC_ROWS],
        "second_pass": "Faz 11: gerçek 10–20 örnek gelince aynı şablonla ikinci ölçüm eklenir.",
    }
