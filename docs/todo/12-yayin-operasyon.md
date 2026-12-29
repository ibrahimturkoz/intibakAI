# Faz 12 – Teslim & Operasyon
Kaynak: `docs/urun/hoca-gorusmesi.md`. Bu faz iki kapıdır. **Kapı A** akademik teslimdir: demo + yazılı rapor + ölçüm sonuçları (md. 2). **Kapı B** kurumsal canlı yayındır; formdaki 43–48 ve 54–61 boş olduğu için Kapı A’nın şartı değildir. Çalışmanın bitirme/tez/prototip olduğu md. 1’de boş.

## Kapı A – Akademik teslim
- [x] Çalışan demo: sentetik (ve izin geldiyse anonim) başvuru → öneri → komisyon ekranı → rapor — sentetik demo; `apps/api/intibak_api/demo_smoke.py`, `apps/api/tests/test_delivery.py`. Anonim veri izni yok
- [x] Yazılı rapor: kapsam, yöntem, ölçüm, sınırlar. Ölçülmemiş yüzde yok. Örnekler sentetik (md. 57 boş) — `docs/teslim/teslim-raporu.md`
- [x] Ölçüm sonuçları Faz 11 sırasıyla eklenir — `docs/teslim/teslim-raporu.md` §4; Aşama A tamam, B ve C bekliyor
- [x] AI’nin yalnız öneri olduğu ve nihai kararın komisyonda kaldığı raporda ve demoda yazılı (md. 3) — `demo-bar.tsx`, PDF/Excel rapor ve `docs/teslim/teslim-raporu.md`
- [x] Kaynak kod: md. 58 boş. Açık kaynak yapılmaz; üniversite/kapalı teslim varsayılanı, aksi yazılı istenirse değişir — `docs/teslim/kaynak-kod-teslimi.md`
- [x] İçerik kullanım izni proje bitimine kadar; bitişte kullanılan paket/kopya imha listesi (md. 42) — `docs/teslim/imha-listesi.md`
- [x] Md. 59–61 boş: resmi yazı taslağı ve ilk muhatap bu kapının gizli işi değil; hoca yönlendirmesi gelmeden birimlere yazı gitmez — **hoca onayı bekliyor**: taslak hazırlanmadı, yazı gönderilmedi
- [x] Demo ortamı: gerçek öğrenci verisi yok. Dış model sözleşmesi yoksa mock/yerel (md. 35–38 boş) — `docs/teslim/demo-ortami.md`; mock model, md. 35–38 Faz 09 kapısında

## Kapı A işletimi
- [ ] Compose ile tekrar üretilebilir demo ortamı — `docker-compose.demo.yml` hazır; `docker compose up` doğrulaması bekliyor
- [x] İzleme: hata, kuyruk, demo maliyeti. Md. 47 boş; harici izleme yok, maskeli kurum içi log — `apps/api/intibak_api/demo_monitor.py`; harici izleme kapalı
- [x] Yedek: demo/sentetik için geri yükleme notu. Gerçek veri yedeği yalnız BARÜ ortamında — `docs/teslim/demo-ortami.md` (yalnız demo/sentetik)
- [x] Kısa kullanım notu: öğrenci yükleme + komisyon karar ekranı — `docs/teslim/kullanim-notu.md`
- [x] Sürüm notu ve değişiklik günlüğü — `CHANGELOG.md`

## Kapı B – Kurumsal canlı yayın (ayrı onay)
Aşağıdakiler formda cevapsız veya resmi birim işidir. Kapı A kapanmış olsa da bunlar bitmeden canlı başvuru açılmaz.
- [ ] Pilot birim adı (md. 21 “Üni”) ve bölüm/komisyon başkanı irtibatı (md. 27) — **bekliyor**
- [ ] Giriş yöntemi BT’den (md. 43 boş); SMTP (md. 46 boş) — **bekliyor**
- [ ] Barındırma BARÜ Bilgi İşlem teyidi (md. 44 boş; md. 25 gerçek veriyi BARÜ sunucusuna bağlar) — **bekliyor**
- [ ] OCR yeri (md. 45 boş; mevcut yerel OCR kararı teyit bekler) — **bekliyor**
- [ ] Prod verisinin geliştirme ortamına kopyalanmaması yazılı teyit (md. 48 boş) — **bekliyor**
- [ ] Model yolu, dış veri zamanı, bütçe (md. 35–37 boş) + hukuk/sözleşme — **bekliyor**
- [ ] KVKK metinleri hukuk müşaviri / KVKK Komisyonu onayı (md. 29) — **bekliyor**
- [ ] Saklama süresi Öğrenci İşleri/hukuk (md. 32); log süresi BT/hukuk (md. 33) — **bekliyor**
- [ ] Veri sorumlusu: md. 28 akademik işareti hukukça teyit edilmeden rol değişmez — **bekliyor**
- [ ] Resmî dosya / sistem kopyası ayrımı işletilir (md. 34) — **bekliyor**
- [ ] KVKK: aydınlatma yayında, silme talebi, saklama süresi dolunca otomatik temizlik — **bekliyor**
- [ ] Kullanım şartları, gizlilik, çerez bildirimi — **bekliyor**
- [ ] CI/CD staging → onay → prod; geri alma. Mavi/yeşil canlı yayın ölçeğinde — **bekliyor**
- [ ] Durum sayfası, destek kanalı, SSS — **bekliyor**
- [ ] Komisyon eğitimi; yayın sonrası izleme — **bekliyor**
- [ ] `/yayin-oncesi` yalnız Kapı B için; Kapı A teslim kontrol listesi ayrı — **bekliyor**

## Bitti Tanımı
- [ ] Kapı A: demo çalışıyor, rapor ve ölçüm teslim paketinde, gerçek veri ve canlı başvuru yok
- [x] Kapı B maddeleri “bekliyor” olarak durur; boş form cevapları tamamlanmış gibi işaretlenmez
