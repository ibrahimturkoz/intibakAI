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
            "Sentetik metin katmanı: 72/72 alan eşleşti (n=5 belge). Taranmış OCR: ölçülecek"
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
        "synthetic": "Sentetik regresyon: 0 ihlal (n=7 başvuru)",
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
            "Faz 11 Aşama A (sentetik): kural sürümü 1.0.1, model mock/mock-local, "
            "n=7 başvuru. Sentetik sonuçlar pilot ölçümü değildir. Md. 49 boş; "
            "docs/urun/basari-metrikleri.md listesi kısaltılmaz."
        ),
        "rows": [dict(row) for row in METRIC_ROWS],
        "second_pass": (
            "Faz 11 ölçüm sırası: Aşama A tamamlandı; Aşama B (10–20 anonim başvuru) bekliyor; "
            "Aşama C (50 başvuru, golden set ≥ 50) bekliyor. "
            "Gerçek örnek gelince aynı şablonla ikinci ölçüm eklenir."
        ),
    }
