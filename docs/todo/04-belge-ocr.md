# Faz 04 – Belge Yükleme & OCR

## Güvenli Yükleme

- [x] Doğrudan-bucket yükleme için presigned URL (kısa ömür, boyut/tür kısıtlı) — `storage/s3.py` (POST policy: tek anahtar, `Content-Type` eşitliği, `content-length-range`, 5 dk) · `POST /applications/{id}/documents/upload-url`
- [x] Magic-byte doğrulama, PDF/görsel sanitizasyonu (gömülü JS, dış bağlantı temizliği) — `documents/files.py` (PDF yalnız sayfa içeriğiyle yeniden kurulur + `scrub`; görsel yeniden kodlanır, metadata atılır)
- [x] Boyut/sayfa limitleri, kullanıcı başına kota — 20 MB / 50 sayfa / 40 MP; kullanıcı başına 20 dosya / 200 MB (config)
- [x] ClamAV taraması → `quarantined|clean` durumu; temiz olmadan işleme yok — `documents/antivirus.py` (clamd INSTREAM, hata = fail-closed)
- [x] UUID dosya adı; özel bucket; sunucu tarafı şifreleme; saklama süresi (lifecycle) — orijinal dosya adı saklanmaz; `ops.cli storage-setup` (SSE-S3 + lifecycle + public policy silme)

## İşleme

- [x] İzole worker (kaynak/zaman limiti, ağ kapalı, root değil) — `Dockerfile.worker`, compose `worker` (uid 10001, read-only, `cap_drop: ALL`, `internal` ağ, mem/cpu/pids limiti, `RLIMIT_AS`, iş zaman aşımı)
- [x] PyMuPDF metin çıkarımı; taranmış sayfa için görsel ön işleme (eğiklik, netleştirme) — `documents/ocr.py` (Tesseract `tur+eng`, karar 12)
- [x] **Okunabilirlik Skoru** (yükleme anında kullanıcıya göster) — `readability_score` + `readability_level` (`good|fair|poor`) belge yanıtında ve SSE'de; arayüz Faz 07
- [x] Vision/LLM ile alan çıkarımı → Pydantic şeması (ders adı, kod, AKTS, T/U saat, not) — `documents/extraction.py`; karar 8 gereği görsel dışarı çıkmaz, yalnız maskeli metin LLM'e gider; LLM yoksa kural tabanlı ayrıştırıcı
- [x] Çıkarım güven skoru; düşük güven → "elle kontrol" bayrağı — satır başına güven (okunabilirlik × alan geçerliliği × iki çıkarıcı uyumu), eşik `EXTRACTION_REVIEW_THRESHOLD=0.75`
- [x] Kişisel veri maskeleme, LLM'e gitmeden önce — `PIIRedactor` + yalnız ders tablosu aralığı gönderilir (başlık/altbilgi düşer); `raw_text` maskeli saklanır
- [x] Idempotent iş (aynı dosya hash'i tekrar işlenmez); retry + dead-letter kuyruğu — sabit Arq job id, SHA-256 ile aynı öğrencinin işlenmiş belgesi yeniden kullanılır; 3 deneme sonra `intibak:documents:dead-letter`
- [x] İlerleme bildirimi (SSE) — `GET /documents/{id}/events` (`progress|done|timeout`)

## Bitti Tanımı

- [ ] Pilot setinde alan çıkarım doğruluğu **ölçüldü** ve kaydedildi (Bekliyor: pilot verisi) — ölçüm aracı hazır: `documents/evaluate.py`; sentetik kontrol koşusu `docs/urun/ocr-dogruluk-olcumu.md`
- [x] Kötü amaçlı PDF/EICAR/bozuk dosya testleri geçti — `test_document_files.py`, `test_document_pipeline.py` (JS/OpenAction/link/ek dosyalı PDF, şifreli PDF, EICAR, bozuk/kesik dosya, sahte uzantı, piksel bombası). Gerçek clamd testi `CLAMAV_TEST_HOST` ile koşar
