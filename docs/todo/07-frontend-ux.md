# Faz 07 – Frontend & Kullanıcı Deneyimi
## Ekranlar
- [ ] Giriş/kayıt, MFA, KVKK onay ekranı
- [ ] Öğrenci: başvuru sihirbazı (adım adım), belge yükleme (sürükle-bırak, kamera ile çekim), okunabilirlik uyarısı, durum takibi
- [ ] Komisyon: bekleyen başvurular, **yan yana karşılaştırma**, skor gerekçesi, kaynak belgeye tıkla, onay/red/not
- [ ] Admin: kullanıcı/rol, kural sürümleri, denetim kayıtları, sistem sağlığı
## UX Kalitesi
- [ ] Skeleton/boş/hata/başarı durumları her ekranda
- [ ] Otomatik taslak kaydı; çift gönderim engeli; geri alma
- [ ] Bildirimler (uygulama içi + e-posta)
- [ ] Mobil öncelikli, koyu/açık tema, Türkçe mikro-metinler
- [ ] Erişilebilirlik WCAG 2.2 AA (axe CI), klavye navigasyonu
- [ ] "AI önerisi, nihai karar komisyonundur" etiketi her sonuçta
- [ ] Yardım/SSS, geri bildirim butonu
## Güvenlik & Performans (frontend)
- [ ] CSP (nonce), güvenlik başlıkları, `dangerouslySetInnerHTML` yok
- [ ] Token'lar JS'ten okunamaz (HttpOnly çerez)
- [ ] Server Components öncelikli; kod bölme; görsel/font optimizasyonu
- [ ] Lighthouse: Performans ≥ 90, Erişilebilirlik ≥ 95
## Bitti Tanımı
- [ ] 5 gerçek kullanıcıyla kullanılabilirlik testi; kritik sorun kalmadı
