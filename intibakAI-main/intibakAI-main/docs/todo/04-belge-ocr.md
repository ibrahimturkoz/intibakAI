# Faz 04 – Belge Yükleme & OCR
## Güvenli Yükleme
- [ ] Doğrudan-bucket yükleme için presigned URL (kısa ömür, boyut/tür kısıtlı)
- [ ] Magic-byte doğrulama, PDF/görsel sanitizasyonu (gömülü JS, dış bağlantı temizliği)
- [ ] Boyut/sayfa limitleri, kullanıcı başına kota
- [ ] ClamAV taraması → `quarantined|clean` durumu; temiz olmadan işleme yok
- [ ] UUID dosya adı; özel bucket; sunucu tarafı şifreleme; saklama süresi (lifecycle)
## İşleme
- [ ] İzole worker (kaynak/zaman limiti, ağ kapalı, root değil)
- [ ] PyMuPDF metin çıkarımı; taranmış sayfa için görsel ön işleme (eğiklik, netleştirme)
- [ ] **Okunabilirlik Skoru** (yükleme anında kullanıcıya göster)
- [ ] Vision/LLM ile alan çıkarımı → Pydantic şeması (ders adı, kod, AKTS, T/U saat, not)
- [ ] Çıkarım güven skoru; düşük güven → "elle kontrol" bayrağı
- [ ] Kişisel veri maskeleme, LLM'e gitmeden önce
- [ ] Idempotent iş (aynı dosya hash'i tekrar işlenmez); retry + dead-letter kuyruğu
- [ ] İlerleme bildirimi (SSE)
## Bitti Tanımı
- [ ] Pilot setinde alan çıkarım doğruluğu **ölçüldü** ve kaydedildi
- [ ] Kötü amaçlı PDF/EICAR/bozuk dosya testleri geçti
