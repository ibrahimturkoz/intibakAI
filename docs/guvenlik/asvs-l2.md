# OWASP ASVS L2 gözden geçirme (pilot yüzeyi)

Tarih: 2026-12-29. Kapsam: İntibakAI web + API + yükleme + kimlik. Canlı kampüs yayını ayrı kapıdır.

| Alan             | L2 beklenti                        | Durum                               |
| ---------------- | ---------------------------------- | ----------------------------------- |
| V1 Mimari        | Tehdit modeli, güven sınırı        | STRIDE + gerçek veri kapısı         |
| V2 Kimlik        | MFA personel, parola, oturum       | Faz 03; SSO BT bekliyor             |
| V3 Oturum        | HttpOnly/Secure/SameSite, rotasyon | Faz 03                              |
| V4 Erişim        | RBAC + nesne sahipliği             | yetki matrisi + IDOR testleri       |
| V5 Girdi         | şema, magic-byte, boyut            | Faz 04                              |
| V7 Hata/log      | genel hata, PII maskeli log        | Faz 09                              |
| V8 Veri          | şifreli alan, saklama taslak       | alan şifreleme; X gün kilitli değil |
| V9 İletişim      | TLS 1.2+, güvenlik başlıkları      | ters vekil + HSTS preload           |
| V10 Zararlı kod  | bağımlılık/konteyner tarama        | CI kırıcı + SBOM                    |
| V12 Dosya        | AV, UUID, özel bucket              | Faz 04                              |
| V13 API          | CORS allow-list, rate limit        | mevcut + pilot ters vekil           |
| V14 Yapılandırma | debug kapalı, sır yönetimi         | Faz 09                              |

Açık: hukuk/BT onayları, WAF, bağımsız dış pentest, BARÜ ağ topolojisi.

İç tarama notu (2026-12-29): pip-audit `CVE-2026-137940` (Pillow ImageMath, CVSS 4.7 Medium). PyPI’de yama sürümü yok. Yükleme TIFF kabul etmez; ImageMath kullanılmaz. Kritik/Yüksek bulgu yok.
