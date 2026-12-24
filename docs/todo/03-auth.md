# Faz 03 – Kimlik & Yetkilendirme
- [x] Kimlik yöntemi: SSO (OIDC) veya e-posta + kurumsal alan adı doğrulaması (sunucu tarafı). Geliştirme: `AUTH_MODE=mock|sso` (karar 2A) — `AUTH_MODE=local` e-posta+alan adı yolu (Bekliyor: gerçek SSO için BT OIDC bilgileri)
- [x] Parola: Argon2id, güçlü parola politikası, sızmış parola kontrolü (HIBP k-anonim)
- [x] Oturum: HttpOnly/Secure/SameSite çerez, access + refresh rotasyonu, çıkışta iptal
- [x] MFA (TOTP/WebAuthn) – akademisyen ve admin için zorunlu — TOTP; WebAuthn sonraki iterasyon
- [x] RBAC: öğrenci / komisyon üyesi / fakülte yöneticisi / sistem admin; kaynak sahipliği kontrolü (IDOR testi)
- [x] Rate limit ve brute-force koruması (IP + hesap), bot koruması (Turnstile/hCaptcha) — çok worker için `RATE_LIMIT_BACKEND=redis` (Deploy: `CAPTCHA_SECRET_KEY` secret manager'dan girilecek)
- [x] E-posta doğrulama, güvenli parola sıfırlama (tek kullanımlık, kısa ömürlü token) — `MAIL_BACKEND=smtp` (STARTTLS/SSL); production'da outbox reddedilir (Deploy: kurum SMTP bilgileri girilecek)
- [x] Oturum listesi / uzaktan çıkış; şüpheli giriş bildirimi — yeni cihaz girişinde SMTP ile bildirim (Deploy: kurum SMTP bilgileri girilecek)
- [x] Giriş/yetki olayları audit log'a
- [x] Yetki matrisi testleri (her rol × her endpoint)
## Bitti Tanımı
- [x] Yetkisiz erişim testlerinin tamamı 401/403 döner
