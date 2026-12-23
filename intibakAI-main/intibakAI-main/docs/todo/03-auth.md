# Faz 03 – Kimlik & Yetkilendirme
- [ ] Kimlik yöntemi: SSO (OIDC) veya e-posta + kurumsal alan adı doğrulaması (sunucu tarafı). Geliştirme: `AUTH_MODE=mock|sso` (karar 2A)
- [ ] Parola: Argon2id, güçlü parola politikası, sızmış parola kontrolü (HIBP k-anonim)
- [ ] Oturum: HttpOnly/Secure/SameSite çerez, access + refresh rotasyonu, çıkışta iptal
- [ ] MFA (TOTP/WebAuthn) – akademisyen ve admin için zorunlu
- [ ] RBAC: öğrenci / komisyon üyesi / fakülte yöneticisi / sistem admin; kaynak sahipliği kontrolü (IDOR testi)
- [ ] Rate limit ve brute-force koruması (IP + hesap), bot koruması (Turnstile/hCaptcha)
- [ ] E-posta doğrulama, güvenli parola sıfırlama (tek kullanımlık, kısa ömürlü token)
- [ ] Oturum listesi / uzaktan çıkış; şüpheli giriş bildirimi
- [ ] Giriş/yetki olayları audit log'a
- [ ] Yetki matrisi testleri (her rol × her endpoint)
## Bitti Tanımı
- [ ] Yetkisiz erişim testlerinin tamamı 401/403 döner
