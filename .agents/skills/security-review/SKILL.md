---
name: security-review
description: Kod değişikliklerinde güvenlik açığı taraması (OWASP, yetki, dosya yükleme, prompt injection, KVKK). Güvenlik denetimi istendiğinde kullan.
---
# Güvenlik İncelemesi
Kontrol listesi (sırayla):
1. **Yetki:** Her endpoint rol + kaynak sahipliği kontrol ediyor mu? (IDOR)
2. **Girdi:** Şema doğrulama var mı? Ham sorgu/komut birleştirme var mı?
3. **Yükleme:** magic-byte, boyut, AV, UUID adı, özel bucket, izole işleme?
4. **AI:** belge içeriği güvenilmez veri olarak mı verilmiş? Çıktı şemayla doğrulanıyor mu? Kişisel veri maskeli mi?
5. **Oturum/Çerez:** HttpOnly/Secure/SameSite, token ömrü, CSRF.
6. **Sır/Log:** kodda sır, log'da kişisel veri var mı?
7. **Bağımlılık:** bilinen CVE, kilit dosyası.
Çıktı: `Önem | Dosya:satır | Sorun | Düzeltme` tablosu, max 10 satır.
