# k6 pilot yük testi (sentetik, mock LLM)

Tarih: 2026-12-29. Ortam: yerel API, `AUTH_MODE=mock`, `LLM_PROVIDER=mock`, `JOB_BACKEND=memory`. Gerçek öğrenci verisi yok.

| Koşu | Süre / VU | Hata | İş başlatma p95 | Parti süresi | Hedef |
|---|---|---|---|---|---|
| 20 başvuru | 1 VU | %0 | 24 ms | 5.7 sn | < 3 dk, p95 < 500 ms |
| 50 başvuru | 1 VU | %0 | 27 ms | 14.4 sn | < 8 dk, hata < %1 |
| Dayanıklılık | 10 VU / 30 sn | %0 | 388 ms | — | 10 eşzamanlı, p95 < 500 ms |
| Giriş LCP | tarayıcı, yerel demo | — | 44 ms | — | LCP < 2.5 sn |

Bu ölçüm sentetik demo yoludur. Kampüs ölçeği ve 2–3× zirve testi Faz 12’dedir. “Yüksek trafik hazır” iddiası yoktur.
