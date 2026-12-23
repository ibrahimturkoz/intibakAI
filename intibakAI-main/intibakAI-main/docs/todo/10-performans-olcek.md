# Faz 10 – Performans & Ölçek (yüksek trafik)
- [ ] Hedefler yaz: eşzamanlı kullanıcı, başvuru/saat, API p95 < 300 ms (iş başlatma), sayfa LCP < 2.5 sn
- [ ] Ağır işler kuyrukta; worker yatay ölçeklenir (kuyruk uzunluğuna göre otomatik ölçekleme)
- [ ] API stateless, ≥ 2 replika, sağlık/hazırlık probları
- [ ] Redis önbellek (katalog, kurallar), ETag/Cache-Control; CDN ile statik içerik
- [ ] DB: indeks denetimi, yavaş sorgu logu, okuma replikası (gerekirse), PgBouncer
- [ ] Rate limit/kota; geri basınç; öncelik kuyruğu (dönem başı yoğunluğu)
- [ ] LLM sağlayıcı limitleri için kuyruk + yeniden deneme + yedek model
- [ ] **Yük testi (k6):** normal, zirve (2-3×), dayanıklılık (soak) senaryoları
- [ ] Kaos/arıza testi: Redis/Qdrant/LLM kesintisinde zarif bozulma ("sıraya alındı" mesajı)
- [ ] Maliyet panosu: başvuru başına token/OCR maliyeti, alarm
- [ ] Kapasite planı dokümanı
## Bitti Tanımı
- [ ] Zirve yük testinde hata oranı < %1, p95 hedefi tutuyor
