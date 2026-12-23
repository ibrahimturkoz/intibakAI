# Faz 09 – Güvenlik Sertleştirme (yayın kapısı)
- [ ] OWASP ASVS L2 kontrol listesi gözden geçirildi
- [ ] OWASP Top 10 + **OWASP LLM Top 10** (prompt injection, veri sızıntısı, aşırı yetki) eşlemesi
- [ ] Güvenlik başlıkları: CSP, HSTS (preload), X-CTO, Referrer-Policy, Permissions-Policy
- [ ] WAF + DDoS koruması (Cloudflare vb.), bot yönetimi
- [ ] TLS 1.2+/1.3, otomatik sertifika, DB/Redis/Qdrant yalnızca özel ağda
- [ ] En az yetki ilkesi: servis hesapları, bucket politikaları, DB rolleri ayrı
- [ ] Sırlar secret manager'da; rotasyon planı; sızıntı durumunda iptal prosedürü
- [ ] Bağımlılık/konteyner/SAST taramaları CI'da **kırıcı** (kritik bulguda build düşer)
- [ ] SBOM üretimi
- [ ] Penetrasyon testi (iç + mümkünse bağımsız dış); bulgular kapatıldı
- [ ] IDOR, SSRF, dosya yükleme, yetki yükseltme özel testleri
- [ ] Audit log değiştirilemezliği ve düzenli inceleme
- [ ] Olay müdahale planı (kim, ne zaman, nasıl; KVKK ihlal bildirimi 72 saat)
- [ ] Hata mesajlarında bilgi sızıntısı yok; debug kapalı
- [ ] Güvenlik iletişim sayfası (`/.well-known/security.txt`)
## Bitti Tanımı
- [ ] Kritik/Yüksek açık bulgu = 0
