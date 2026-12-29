# Faz 07 – Frontend & Kullanıcı Deneyimi
Kaynak: `docs/urun/hoca-gorusmesi.md`. AI önerisi her sonuçta görünür; nihai karar komisyonundur (md. 3). Md. 52 (komisyon ekranı içeriği) formda boş; mevcut insan-döngü ekranı korunur.

## Ekranlar
- [x] Giriş: md. 43 boş. Pilot için mevcut kurumsal e-posta + MFA yolu; SSO, BT bilgisi gelince — Pilot: mock + e-posta/MFA. SSO BT bilgisi gelince açılır.
- [x] KVKK aydınlatma ekranı. İşleme dayanağı açık rıza değil: kanun / hukuki yükümlülük / öğrencinin hakkı (md. 30). Metin onayı hukuk müşaviri / KVKK Komisyonu (md. 29) gelmeden “taslak” kalır — Metin taslak; hukuk onayı bekleniyor.
- [x] Açık rıza yalnız isteğe bağlı işler için: anonim pilot ölçümü + bildirim (md. 31). Başvuru bu rızaya bağlanmaz
- [x] Öğrenci: başvuru sihirbazı; tür seçimi muafiyet / DGS / yatay geçiş (md. 6). Belge yükleme, okunabilirlik uyarısı, durum takibi
- [x] Yabancı dil + onaylı Türkçe içerik yok: “eksik evrak / elle kontrol” uyarısı; başvuru durmaz, ön inceleme sonucu komisyona gider (md. 18)
- [x] Komisyon: bekleyen başvurular, yan yana karşılaştırma, skor gerekçesi, kaynak belge/sayfa, ham not + YÖK/üniversite dönüşümü (md. 19), onay / red / değişiklik + gerekçe
- [x] Komisyon işlemleri: %50 AKTS istisnası işareti (md. 9), 2’den fazla kaynak birleştirme (md. 14), bir kaynağın birden fazla hedefe sayılması (md. 15) — her biri gerekçesiz kaydedilemez
- [x] Belirsiz eşleme ve md. 5/8 satırı “komisyona bırak” olarak görünür; sistem önerisi gizlenmez ama karar kilitlenmez (md. 13, 20)
- [x] Admin: kullanıcı/rol, kural sürümleri, denetim kayıtları, sistem sağlığı
- [x] Lisansüstü başvuru türü bu fazda açılmaz (md. 5 çelişkili)

## UX Kalitesi
- [x] Skeleton/boş/hata/başarı durumları her ekranda
- [x] Otomatik taslak kaydı; çift gönderim engeli; geri alma
- [x] Bildirimler: uygulama içi zorunlu. E-posta, md. 46 boş olduğu için kurum SMTP gelene kadar zorunlu teslim maddesi değil — Uygulama içi bildirim tamam; SMTP bekleniyor.
- [x] Mobil öncelikli, koyu/açık tema, Türkçe mikro-metinler
- [x] Erişilebilirlik WCAG 2.2 AA (axe CI), klavye navigasyonu
- [x] “AI önerisi, nihai karar komisyonundur” etiketi her sonuçta
- [x] Yardım/SSS, geri bildirim butonu

## Güvenlik & Performans (frontend)
- [x] CSP (nonce), güvenlik başlıkları, `dangerouslySetInnerHTML` yok
- [x] Token’lar JS’ten okunamaz (HttpOnly çerez)
- [x] Server Components öncelikli; kod bölme; görsel/font optimizasyonu
- [x] Lighthouse: Performans ≥ 90, Erişilebilirlik ≥ 95 — Yerel production: `/login` 95/100, `/help` 96/100.
- [x] Gerçek kimlikli belge ekranı yalnız BARÜ ortamında düşünülür (md. 25). Geliştirme arayüzü sentetik veriyle biter (md. 7)

## Bitti Tanımı
- [x] Sentetik başvuru ile öğrenci → komisyon akışı uçtan uca yürür; AI çıktısı karar olarak kaydolmaz
- [ ] Kullanılabilirlik: md. 53 boş. En az 1–2 komisyon üyesiyle deneme hedeflenir; kişi sayısı netleşmeden “5 gerçek kullanıcı” bitti sayılmaz — Komisyon üyesi denemesi ve kişi sayısı henüz yok.
