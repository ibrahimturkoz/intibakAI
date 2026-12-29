# OWASP Top 10 + OWASP LLM Top 10 eşlemesi

| Risk | Kontrol |
|---|---|
| A01 Broken Access Control | RBAC, IDOR 404, yetki matrisi |
| A02 Cryptographic Failures | TLS 1.2+, alan şifreleme, SSE-S3 |
| A03 Injection | ORM, Pydantic, CSP, belge = veri |
| A04 Insecure Design | insan-döngüde, dış model kapalı |
| A05 Security Misconfiguration | debug kapalı, docs kapalı, başlıklar |
| A06 Vulnerable Components | pnpm audit, pip-audit, Trivy, SBOM |
| A07 Auth Failures | rate limit, MFA, genel giriş hatası |
| A08 Integrity Failures | kilit dosyası, imzalı rapor kopyası |
| A09 Logging Failures | audit ekle-sadece, maskeli log |
| A10 SSRF | giden URL allow-list, yönlendirme kapalı |
| LLM01 Prompt Injection | belge ayrı veri bloğu |
| LLM02 Sensitive Disclosure | PII maskesi; dış modele metin yok |
| LLM03 Supply Chain | kilitli bağımlılık, SBOM |
| LLM04 Data Poisoning | öğrenci belgesi RAG/eğitim yok |
| LLM05 Output Handling | şema doğrulama |
| LLM06 Excessive Agency | araç yetkisi minimum; karar yazılmaz |
| LLM07 Prompt Leakage | sistem prompt'u kullanıcıya dönmez |
| LLM08 Vector Weakness | institution_id filtresi |
| LLM09 Misinformation | kaynaksız iddia reddi |
| LLM10 Unbounded Consumption | kota, zaman aşımı, maliyet limiti 0 |
