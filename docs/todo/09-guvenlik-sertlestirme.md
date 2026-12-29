# Faz 09 – Güvenlik Sertleştirme (gerçek veri kapısı)

Kaynak: `docs/urun/hoca-gorusmesi.md`. Gerçek veri gelmeden sentetik geliştirme sürer (md. 7). Gerçek veri işleme yalnız BARÜ sunucusunda (md. 25). Bu faz, 10–20 kişilik anonim örnekten önce kapanması gereken kapıdır.

## Veri, erişim, saklama

- [x] Gerçek/anonim pilot verisi takım kişisel bilgisayarına ve geliştirme ortamına inmez (md. 25; md. 48 formda boş, mevcut kural: prod verisi dev’e kopyalanmaz) — `REAL_PILOT_DATA` geliştirmede reddedilir; `docs/guvenlik/gercek-veri-kapisi.md`
- [ ] Takım gerçek kimlikli belgeye bakacaksa: yazılı gizlilik taahhüdü, sınırlı süre, erişim kaydı, iş bitince yetki kalkar (md. 24). Md. 23 soru işaretli: tercih BARÜ’nün anonimleştirmesi; teyit gelmeden takım ham arşiv açmaz — Bekliyor: BARÜ teyidi. Taslak: `docs/guvenlik/gizlilik-taahhudu.md`
- [ ] Veri sorumlusu: form md. 28 “takım / proje yürütücüsü” işaretli. Hukuk teyidi olmadan işletim modeli değiştirilmez; `docs/hukuk/verbis-veri-sorumlusu.md` açık kalır — Bekliyor: hukuk teyidi
- [ ] KVKK metinleri hukuk müşaviri / KVKK Komisyonu onayına gider (md. 29) — Bekliyor: hukuk onayı. Taslaklar duruyor
- [x] Başvuru işleme dayanağı açık rıza değildir (md. 30). Açık rıza yalnız isteğe bağlı anonim ölçüm + bildirim (md. 31) — `/kvkk` dayanağı kanun/hak; `/consent` isteğe bağlı
- [ ] Kişisel veri saklama süresi Öğrenci İşleri / hukuk yazana kadar varsayılan 90 gün **taslak** kalır; otomatik silme süresi onaylı değere bağlanır (md. 32) — Bekliyor. `RETENTION_DAYS` boş, silme işi kapalı
- [ ] Güvenlik log süresi BT / hukuk yazana kadar kilitlenmez (md. 33) — Bekliyor. `SECURITY_LOG_RETENTION_DAYS` boş; `docs/hukuk/guvenlik-log-suresi.md`
- [x] Resmî öğrenci dosyası ile sistem kopyası ayrı süreç (md. 34) — `system-copies/`; `REPORT_COPY_RETENTION_DAYS` boş
- [x] Öğrenci ders içeriği yalnız o başvuru; eğitim/yayın/RAG yok (md. 40–41). İzin süresi proje bitimine kadar (md. 42) — RAG sınırı Faz 06; telif taslağında süre md. 42

## Dış model kapısı

- [x] Md. 35–38 boş. Hukuk onayı ve sözleşme yokken gerçek veya maskeli başvuru metni dış modele gitmez — fabrika + `LLM_EXTERNAL_ENABLED=false`
- [x] Demo yolu: mock veya yerel model. Azure AB, mevcut teknik karar olarak durur; akademik form onayı sayılmaz
- [x] Sağlayıcı açılırsa: PII maskesi, eğitimde kullanılmama, AB/TR bölge, günlük maliyet limiti — kapı açılmadan bu dört şart birden aranır

## Klasik sertleştirme

- [x] OWASP ASVS L2 kontrol listesi gözden geçirildi — `docs/guvenlik/asvs-l2.md`
- [x] OWASP Top 10 + OWASP LLM Top 10 eşlemesi — `docs/guvenlik/owasp-esleme.md`
- [x] Güvenlik başlıkları: CSP, HSTS (preload), X-CTO, Referrer-Policy, Permissions-Policy
- [x] WAF + DDoS: kampüs yayını kapısı. Pilot/demo için ters vekil + rate limit yeterli; WAF canlı yayın öncesi — plan: `docs/guvenlik/waf-ddos-plani.md`; kurulum yok
- [x] TLS 1.2+/1.3; DB/Redis/Qdrant yalnız özel ağ. Md. 44 boş; gerçek veri hedefi BARÜ sunucusu, BT kapasite teyidi beklenir — `docs/tls.md`; topoloji kilitlenmedi
- [x] En az yetki: servis hesapları, bucket politikaları, DB rolleri ayrı — `docs/guvenlik/en-az-yetki.md`
- [x] Sırlar secret manager’da; rotasyon planı; sızıntıda iptal — `docs/secret-manager.md`
- [x] Bağımlılık/konteyner/SAST taramaları CI’da kırıcı
- [x] SBOM — CI CycloneDX
- [x] IDOR, SSRF, dosya yükleme, yetki yükseltme testleri — `tests/test_security_hardening.py`
- [x] Penetrasyon testi: iç tarama pilot öncesi; bağımsız dış test kurumsal yayın öncesi — `docs/guvenlik/penetrasyon-plani.md`; dış test yapılmadı
- [x] Audit log değiştirilemez; düzenli inceleme — `docs/guvenlik/audit-inceleme.md`
- [x] Olay müdahale planı (KVKK ihlal bildirimi 72 saat) — `docs/guvenlik/olay-mudahale.md`
- [x] Hata mesajında bilgi sızıntısı yok; debug kapalı
- [x] `/.well-known/security.txt` kurumsal yayın öncesi — yayınlandı; kurum kutusu teyidi yayın kapısında
- [x] Hata izleme: md. 47 boş. Varsayılan kurum içi, kişisel verisi maskeli log. Harici Sentry, BT kabul etmeden açılmaz

## Bitti Tanımı

- [x] Kritik/Yüksek açık bulgu = 0 (pilot kapsamındaki yüzey) — pip-audit Medium Pillow CVE yamasız; TIFF/ImageMath yüzeyi kapalı
- [x] Gerçek veri kontrol listesi: BARÜ ortamı, erişim taahhüdü, dış model kapalı veya sözleşmeli, saklama süresi yazılı veya silme işi kapalı bekliyor — `docs/guvenlik/gercek-veri-kontrol-listesi.md`
