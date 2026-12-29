# Pilot performans hedefleri (Faz 10)

Kapsam: 1 fakülte, 50 geçmiş başvuru, gerçek ölçüm önce 10–20 örnek. Bu sayılar **pilot SLO**’dur; ölçüm sonucu değildir. Kampüs geneli yüksek trafik bu belgede yoktur.

| Hedef | Değer | Ölçüm |
|---|---|---|
| Eşzamanlı kullanıcı | 10 | k6 VU |
| İş başlatma API p95 | < 500 ms | `POST` belge complete / başvuru submit → `202` |
| 10–20 başvuruluk parti | < 3 dk | gönderimden öneri hazır olana, sentetik + mock/yerel |
| 50 başvuruluk parti | < 8 dk | aynı yol |
| Sayfa LCP | < 2.5 sn | giriş ve öğrenci ana sayfa, yerel demo |
| 50 koşu hata oranı | < %1 | k6 |

Ağır iş (OCR, RAG indeks, ajan önerisi) kuyruktadır. API `202 + job_id` döner; ilerleme SSE iledir.

Dış model kapısı kapalıdır (md. 35–38 boş). Kuyruk mock/yerel yolda çalışır. Günlük maliyet üst sınırı `LLM_DAILY_COST_LIMIT` config değeridir; sabit Azure bütçe sayısı yazılmaz.

Mevcut DB havuzu (`DB_POOL_SIZE=5`, `DB_MAX_OVERFLOW=5`) ve PgBouncer (`DEFAULT_POOL_SIZE=20`) korunur. Okuma replikası, yatay worker, CDN, WAF önü ve dönem başı 2–3× yük testi Faz 12 kurumsal kapıdadır.

Kapasite: `docs/performans/kapasite-notu.md`.
