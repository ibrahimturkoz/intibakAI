# Faz 03 – Kimlik & Yetkilendirme
- [x] Kimlik yöntemi: SSO (OIDC) veya e-posta + kurumsal alan adı doğrulaması (sunucu tarafı). Geliştirme: `AUTH_MODE=mock|sso` (karar 2A) — `AUTH_MODE=local` e-posta+alan adı yolu (Bekliyor: gerçek SSO için BT OIDC bilgileri)
- [x] Parola: Argon2id, güçlü parola politikası, sızmış parola kontrolü (HIBP k-anonim)
- [x] Oturum: HttpOnly/Secure/SameSite çerez, access + refresh rotasyonu, çıkışta iptal
- [x] MFA (TOTP/WebAuthn) – akademisyen ve admin için zorunlu — TOTP; WebAuthn sonraki iterasyon
- [x] RBAC: öğrenci / komisyon üyesi / fakülte yöneticisi / sistem admin; kaynak sahipliği kontrolü (IDOR testi)
- [ ] Rate limit ve brute-force koruması (IP + hesap), bot koruması (Turnstile/hCaptcha) (Bekliyor: Turnstile/hCaptcha secret anahtarı; rate limit + doğrulayıcı hazır, çok worker için Redis store)
- [ ] E-posta doğrulama, güvenli parola sıfırlama (tek kullanımlık, kısa ömürlü token) (Bekliyor: SMTP ayarı; token akışı hazır, şimdilik `OutboxMailer`)
- [ ] Oturum listesi / uzaktan çıkış; şüpheli giriş bildirimi (Bekliyor: SMTP ayarı; liste, uzaktan çıkış ve yeni cihaz tespiti hazır)
- [x] Giriş/yetki olayları audit log'a
- [x] Yetki matrisi testleri (her rol × her endpoint)
## Bitti Tanımı
- [x] Yetkisiz erişim testlerinin tamamı 401/403 döner
