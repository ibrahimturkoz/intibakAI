---
description: Yüksek trafik ve hız kuralları.
trigger: model_decision
---
# Performans & Ölçeklenebilirlik
- **Ağır işi istek içinde yapma.** OCR/embedding/ajan analizi → kuyruk (Redis + Arq/Celery) → worker. API hemen `202 + job_id` döner; ilerleme SSE/WebSocket ile.
- API stateless; yatay ölçeklenir. Oturum/önbellek Redis'te.
- DB: bağlantı havuzu (PgBouncer), doğru indeksler, `EXPLAIN` ile doğrula, N+1 yasak, sayfalama (cursor) zorunlu.
- Önbellek: sık okunan ders kataloğu/mevzuat için Redis + ETag; embedding sonuçlarını içerik hash'iyle önbellekle (aynı ders tekrar işlenmez).
- LLM maliyet/hız: model katmanlama (ucuz model ayrıştırma, güçlü model karar), toplu istek, zaman aşımı + retry (jitter), devre kesici, günlük bütçe limiti.
- Qdrant: doğru HNSW/quantization ayarı, payload indeksleri (üniversite, bölüm, yıl).
- Frontend hedefleri: LCP < 2.5 sn, INP < 200 ms, CLS < 0.1. Server Components öncelikli; `next/image`, `next/font`, dinamik import, gereksiz client JS yok.
- Rate limit + kota (kullanıcı ve IP başına). Büyük başvuru dönemi için kuyruk önceliği ve geri basınç (backpressure).
- Her yeni endpoint için p95 hedefi yaz; `k6` yük testi senaryosu ekle.
