# Değişiklik günlüğü

## 0.12.0 – 2026-12-29

### Sürüm notu: Faz 12 Kapı A (akademik teslim)

Sentetik demo, yazılı teslim raporu ve Faz 11 Aşama A ölçümleri teslim paketinde birleştirildi. Bu sürüm akademik demo içindir; kurumsal canlı yayın (Kapı B) bekliyor.

- Eklendi: `docker-compose.demo.yml` ile tekrar üretilebilir demo ortamı.
- Eklendi: demo uçtan uca doğrulama betiği (`intibak_api.demo_smoke`) ve CI demo işi.
- Eklendi: teslim paketi `docs/teslim/` (rapor, kaynak kod teslimi, imha listesi, demo ortamı, kullanım notu).
- Eklendi: demo arayüzünde ve raporlarda "AI yalnız öneri üretir, nihai karar komisyonundur" ifadesi.
- Eklendi: hata, kuyruk ve demo maliyeti için maskeli yerel log.
- Eklendi: demo verisi yedekleme ve geri yükleme komutları.
- Güncellendi: rapor ölçüm eki Faz 11 Aşama A sonuçlarını kullanır.
- Düzeltildi: Docker derleme bağlamı API'nin ihtiyaç duyduğu kural ve sentetik senaryo dosyalarını içerir.

### Bilinen sınırlar

Mock model, sentetik veri, demoda kapalı belge yükleme. Ayrıntı: `docs/kalite/hata-butcesi-bilinen-sorunlar.md`.

## Önceki sürümler

| Faz | Değişiklik |
|---|---|
| Demo | Sıfırlanabilir sentetik demo modu ve tek tıkla rol değiştirme |
| 11 | Test paketleri ve Aşama A sentetik ölçüm raporu |
| 10 | Pilot kuyruk, önbellek, hız sınırı ve yük testi |
| 09 | Gerçek veri, dış model ve harici izleme kapıları |
| 08 | PDF/Excel rapor, doğrulama ve ölçüm eki |
| 07 | Öğrenci sihirbazı ve komisyon inceleme ekranı |
| 06 | LangGraph öneri motoru |
| 05 | RAG ve Qdrant |
| 04 | Belge yükleme ve OCR |
| 03 | Kimlik doğrulama ve rol tabanlı yetki |
| 02 | Veritabanı şeması ve denetim izi |
| 01 | Monorepo, Compose ve CI |
| 00 | Hazırlık ve karar taslakları |
