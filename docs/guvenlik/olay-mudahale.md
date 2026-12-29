# Olay müdahale planı (KVKK 72 saat)

## Sınıflar
1. Hesap ele geçirme / yetkisiz erişim
2. Belge veya PII sızıntısı
3. Sır sızıntısı (anahtar, DSN)
4. Dış modele yanlışlıkla veri gitmesi

## Adımlar
1. Tespit: audit + maskeli log + korelasyon kimliği
2. Sınırla: oturum iptali, sır rotasyonu, dış model kapısını kapat
3. Değerlendir: etkilenen kişi sayısı, veri kategorisi
4. Bildir: veri sorumlusu üzerinden **72 saat** içinde KVKK ihlal bildirimi (hukuk)
5. İyileştir: kök neden, test, kayıt

Sırlar: `docs/secret-manager.md` — sızıntıda derhal iptal.
İletişim taslağı hukuk onayına gider; bu metin taslaktır.
