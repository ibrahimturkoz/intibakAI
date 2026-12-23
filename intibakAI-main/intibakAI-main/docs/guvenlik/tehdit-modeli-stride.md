# Tehdit modeli (STRIDE) – 1 sayfa

Tarih: 2026-12-23. Kapsam: İntibakAI web + API + OCR/LLM + depolama. AI nihai karar vermez.

## Varlıklar
Öğrenci kimliği ve transkript; ders içerikleri; AI önerisi ve komisyon kararı; kural tablosu; kimlik bilgileri/oturum; denetim logları; model/API anahtarları.

## Saldırganlar
Dış saldırgan; yetkisiz öğrenci; kötü niyetli iç kullanıcı; ele geçirilmiş tedarikçi (OCR/LLM/barındırma); meraklı geliştirici (yanlış ortamda gerçek veri).

## Yüzeyler
Web yükleme, API, SSO/e-posta girişi, PostgreSQL, Qdrant, Redis, nesne depolama, LLM/OCR uçları, yönetim paneli, yedekler, CI sırları.

| STRIDE | Örnek tehdit | Önlem (hedef) |
|---|---|---|
| Spoofing | Sahte oturum, çalıntı hesap | SSO veya MFA; kısa oturum; sunucu tarafı yetki |
| Tampering | Kural YAML veya not değiştirme | Sürümlü kural; yazma yetkisi; bütünlük logu |
| Repudiation | “Bu kararı ben vermedim” | Değiştirilemez denetim izi: kim, ne zaman, hangi öneri/karar |
| Information disclosure | Transkript sızıntısı, logda PII, prompt sızıntısı | Şifreleme, en az yetki, log redaksiyonu, TR/AB bölge, eğitim kapalı |
| Denial of service | Yükleme/OCR kuyruğunu doldurma | Boyut/oran limiti, kuyruk, zaman aşımı |
| Elevation of privilege | Öğrencinin komisyon API’sine erişmesi | RBAC; nesne düzeyinde yetki; IDOR testleri |

## Kötüye kullanım
Sahte transkript yükleme: OCR + insan kontrolü; belge doğrulama kodu. Prompt injection ile kural aşma: kurallar yapılandırılmış tablodan, model metninden değil. Toplu indirme: dışa aktarma yetkisi ve kota.

## Artık risk
Yurt dışı model seçilirse aktarım hukuku; yerel model seçilirse kapasite. İkisi de hukuk/BT kararına bağlı.
