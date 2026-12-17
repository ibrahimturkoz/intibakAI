---
description: Güvenlik kuralları – kimlik, veri, yükleme, AI. Her zaman uygula.
trigger: always_on
---
# Güvenlik Kuralları (OWASP ASVS + KVKK)

## Kimlik & Yetki
- Kimlik: kurumsal SSO (OIDC) tercih; yoksa e-posta doğrulama + kurumsal alan adı kontrolü sunucuda yapılır.
- Parola: Argon2id. Oturum: HttpOnly + Secure + SameSite=Lax çerez, kısa ömürlü access + rotasyonlu refresh.
- Akademisyen/yönetici için MFA zorunlu. RBAC: öğrenci / komisyon üyesi / admin. **Her** endpoint'te sunucu tarafı yetki kontrolü (IDOR'a karşı: kaynak sahibi doğrulanır).
- Giriş/parola sıfırlama için rate limit + hesap kilitleme + genel hata mesajı (kullanıcı sızdırma yok).

## Girdi & Çıktı
- Tüm girdi Pydantic/Zod ile şema doğrulanır (allow-list). Ham SQL yok; parametrik sorgu/ORM.
- Çıktı kodlanır; `dangerouslySetInnerHTML` yasak. CSP, HSTS, X-Content-Type-Options, Referrer-Policy, frame-ancestors başlıkları zorunlu.
- CSRF: çerez kullanılan state-değiştiren isteklerde token veya SameSite + Origin kontrolü.
- CORS: sadece bilinen origin'ler. `*` yasak.

## Dosya Yükleme (en riskli yüzey)
- İzinli tür: PDF/PNG/JPG. **Magic-byte** doğrulaması (uzantıya güvenme), boyut ve sayfa limiti.
- Antivirüs taraması (ClamAV) sonrası işlenir; karantina durumu. Dosya adı yeniden üretilir (UUID).
- Depolama: özel bucket, presigned URL (kısa ömür), sunucu tarafı şifreleme. Yüklenen dosya asla doğrudan servis edilmez.
- PDF/görsel işleme izole worker'da (kaynak/zaman limiti, ağ erişimi kapalı).

## Yapay Zeka Güvenliği
- **Prompt injection**: belge içeriği = güvenilmez veri. Sistem talimatından ayrı bölümde, açıkça "veri" olarak ver; belge içindeki talimatlar yok sayılır.
- LLM çıktısı şema ile doğrulanır (structured output); serbest metin doğrudan DB/komuta gitmez.
- Ajanların araç yetkileri minimum. Her karar kaynak göstermek (belge+sayfa) zorunda; kaynaksız iddia reddedilir.
- Üçüncü taraf LLM'e giden veride kişisel veri **maskelenir** (ad, TC, öğrenci no). Sağlayıcıda eğitime kullanım kapalı olmalı.

## Veri & KVKK
- Aydınlatma metni + açık rıza ekranı. Veri minimizasyonu, saklama süresi, silme/anonimleştirme akışı.
- Kişisel alanlar uygulama düzeyinde şifreli (TC kimlik, öğrenci no). TLS 1.2+ her yerde, DB bağlantısı dahil.
- Denetim izi (audit log): kim, ne zaman, hangi kaydı gördü/değiştirdi. Loglarda kişisel veri yok.
- Yurt dışı AI sağlayıcılarına aktarım için hukuki dayanak belgelenmeli (bkz. `docs/todo/00-hazirlik.md`).

## Tedarik Zinciri & Sırlar
- Sırlar `.env` değil secret manager. `.env*` .gitignore'da. Pre-commit: gitleaks.
- Bağımlılıklar kilitli (lockfile); Dependabot/`pnpm audit`/`pip-audit` CI'da. Paket sürümü uydurma.
