# Faz 09 – Güvenlik Sertleştirme (gerçek veri kapısı)
Kaynak: `docs/urun/hoca-gorusmesi.md`. Gerçek veri gelmeden sentetik geliştirme sürer (md. 7). Gerçek veri işleme yalnız BARÜ sunucusunda (md. 25). Bu faz, 10–20 kişilik anonim örnekten önce kapanması gereken kapıdır.

## Veri, erişim, saklama
- [ ] Gerçek/anonim pilot verisi takım kişisel bilgisayarına ve geliştirme ortamına inmez (md. 25; md. 48 formda boş, mevcut kural: prod verisi dev’e kopyalanmaz)
- [ ] Takım gerçek kimlikli belgeye bakacaksa: yazılı gizlilik taahhüdü, sınırlı süre, erişim kaydı, iş bitince yetki kalkar (md. 24). Md. 23 soru işaretli: tercih BARÜ’nün anonimleştirmesi; teyit gelmeden takım ham arşiv açmaz
- [ ] Veri sorumlusu: form md. 28 “takım / proje yürütücüsü” işaretli. Hukuk teyidi olmadan işletim modeli değiştirilmez; `docs/hukuk/verbis-veri-sorumlusu.md` açık kalır
- [ ] KVKK metinleri hukuk müşaviri / KVKK Komisyonu onayına gider (md. 29)
- [ ] Başvuru işleme dayanağı açık rıza değildir (md. 30). Açık rıza yalnız isteğe bağlı anonim ölçüm + bildirim (md. 31)
- [ ] Kişisel veri saklama süresi Öğrenci İşleri / hukuk yazana kadar varsayılan 90 gün **taslak** kalır; otomatik silme süresi onaylı değere bağlanır (md. 32)
- [ ] Güvenlik log süresi BT / hukuk yazana kadar kilitlenmez (md. 33)
- [ ] Resmî öğrenci dosyası ile sistem kopyası ayrı süreç (md. 34)
- [ ] Öğrenci ders içeriği yalnız o başvuru; eğitim/yayın/RAG yok (md. 40–41). İzin süresi proje bitimine kadar (md. 42)

## Dış model kapısı
- [ ] Md. 35–38 boş. Hukuk onayı ve sözleşme yokken gerçek veya maskeli başvuru metni dış modele gitmez
- [ ] Demo yolu: mock veya yerel model. Azure AB, mevcut teknik karar olarak durur; akademik form onayı sayılmaz
- [ ] Sağlayıcı açılırsa: PII maskesi, eğitimde kullanılmama, AB/TR bölge, günlük maliyet limiti

## Klasik sertleştirme
- [ ] OWASP ASVS L2 kontrol listesi gözden geçirildi
- [ ] OWASP Top 10 + OWASP LLM Top 10 eşlemesi
- [ ] Güvenlik başlıkları: CSP, HSTS (preload), X-CTO, Referrer-Policy, Permissions-Policy
- [ ] WAF + DDoS: kampüs yayını kapısı. Pilot/demo için ters vekil + rate limit yeterli; WAF canlı yayın öncesi
- [ ] TLS 1.2+/1.3; DB/Redis/Qdrant yalnız özel ağ. Md. 44 boş; gerçek veri hedefi BARÜ sunucusu, BT kapasite teyidi beklenir
- [ ] En az yetki: servis hesapları, bucket politikaları, DB rolleri ayrı
- [ ] Sırlar secret manager’da; rotasyon planı; sızıntıda iptal
- [ ] Bağımlılık/konteyner/SAST taramaları CI’da kırıcı
- [ ] SBOM
- [ ] IDOR, SSRF, dosya yükleme, yetki yükseltme testleri
- [ ] Penetrasyon testi: iç tarama pilot öncesi; bağımsız dış test kurumsal yayın öncesi
- [ ] Audit log değiştirilemez; düzenli inceleme
- [ ] Olay müdahale planı (KVKK ihlal bildirimi 72 saat)
- [ ] Hata mesajında bilgi sızıntısı yok; debug kapalı
- [ ] `/.well-known/security.txt` kurumsal yayın öncesi
- [ ] Hata izleme: md. 47 boş. Varsayılan kurum içi, kişisel verisi maskeli log. Harici Sentry, BT kabul etmeden açılmaz

## Bitti Tanımı
- [ ] Kritik/Yüksek açık bulgu = 0 (pilot kapsamındaki yüzey)
- [ ] Gerçek veri kontrol listesi: BARÜ ortamı, erişim taahhüdü, dış model kapalı veya sözleşmeli, saklama süresi yazılı veya silme işi kapalı bekliyor
