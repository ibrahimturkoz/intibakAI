# Faz 10 – Performans & Ölçek
Kaynak: `docs/urun/hoca-gorusmesi.md`. Pilot ölçeği 1 fakülte / 50 geçmiş başvuru (md. 4); gerçek ölçüm önce 10–20 örnek (md. 22). Teslim akademik demo + rapor + ölçümdür (md. 2). Kampüs geneli yüksek trafik bu fazın bitti şartı değildir; kurumsal yayın kapısına bırakılır.

## Pilot hedefleri (şimdi yazılacak)
- [ ] Hedefler: pilot eşzamanlı kullanıcı, 10–20 ve 50 başvuruluk parti süresi, API p95 (iş başlatma), sayfa LCP < 2.5 sn
- [ ] Ağır işler kuyrukta (OCR, RAG, ajan). API hemen `202 + job_id`; ilerleme SSE
- [ ] API stateless; sağlık/hazırlık probları. Pilot için tek BARÜ ortamı yeterli; ≥2 replika canlı yayın hedefi
- [ ] Redis önbellek (katalog, kurallar), ETag/Cache-Control
- [ ] DB: indeks denetimi, yavaş sorgu logu. Okuma replikası ve PgBouncer kampüs ölçeğinde yeniden bakılır; mevcut havuz ayarı korunur
- [ ] Rate limit/kota; geri basınç. Dönem başı öncelik kuyruğu canlı yayın maddesi
- [ ] LLM yoksa mock/yerel yolda kuyruk çalışır (md. 35–38 boş; dış model kapısı Faz 09). Sağlayıcı açılırsa limit, yeniden deneme, yedek model
- [ ] Yük testi (k6): 10–20 başvuru, 50 başvuru, sentetik tekrarla kısa dayanıklılık. 2–3× zirve senaryosu pilot ölçümünden sonra
- [ ] Kesinti: Redis/Qdrant/LLM yokken “sıraya alındı” veya mock yedek; başvuru kaybolmaz
- [ ] Maliyet: başvuru başına token/OCR. Md. 37 boş; Azure bütçe sahibi yok, günlük üst sınır config’te
- [ ] Kapasite notu: pilot 50 başvuru. Kampüs kapasite planı ayrı belge, BT teyidiyle

## Canlı yayın için ertelenen
- [ ] Yatay worker ölçekleme, CDN, WAF önü, okuma replikası, dönem başı 2–3× yük testi — Faz 12 kurumsal kapı

## Bitti Tanımı
- [ ] 50 sentetik/anonim başvuruluk koşuda hata oranı < %1 ve yazılan pilot p95 hedefi tutuyor
- [ ] Kampüs ölçeği ölçülmeden “yüksek trafik hazır” yazılmaz
