# Faz 12 – Teslim & Operasyon
Kaynak: `docs/urun/hoca-gorusmesi.md`. Bu faz iki kapıdır. **Kapı A** akademik teslimdir: demo + yazılı rapor + ölçüm sonuçları (md. 2). **Kapı B** kurumsal canlı yayındır; formdaki 43–48 ve 54–61 boş olduğu için Kapı A’nın şartı değildir. Çalışmanın bitirme/tez/prototip olduğu md. 1’de boş.

## Kapı A – Akademik teslim
- [ ] Çalışan demo: sentetik (ve izin geldiyse anonim) başvuru → öneri → komisyon ekranı → rapor
- [ ] Yazılı rapor: kapsam, yöntem, ölçüm, sınırlar. Ölçülmemiş yüzde yok. Örnekler sentetik (md. 57 boş)
- [ ] Ölçüm sonuçları Faz 11 sırasıyla eklenir
- [ ] AI’nin yalnız öneri olduğu ve nihai kararın komisyonda kaldığı raporda ve demoda yazılı (md. 3)
- [ ] Kaynak kod: md. 58 boş. Açık kaynak yapılmaz; üniversite/kapalı teslim varsayılanı, aksi yazılı istenirse değişir
- [ ] İçerik kullanım izni proje bitimine kadar; bitişte kullanılan paket/kopya imha listesi (md. 42)
- [ ] Md. 59–61 boş: resmi yazı taslağı ve ilk muhatap bu kapının gizli işi değil; hoca yönlendirmesi gelmeden birimlere yazı gitmez
- [ ] Demo ortamı: gerçek öğrenci verisi yok. Dış model sözleşmesi yoksa mock/yerel (md. 35–38 boş)

## Kapı A işletimi
- [ ] Compose ile tekrar üretilebilir demo ortamı
- [ ] İzleme: hata, kuyruk, demo maliyeti. Md. 47 boş; harici izleme yok, maskeli kurum içi log
- [ ] Yedek: demo/sentetik için geri yükleme notu. Gerçek veri yedeği yalnız BARÜ ortamında
- [ ] Kısa kullanım notu: öğrenci yükleme + komisyon karar ekranı
- [ ] Sürüm notu ve değişiklik günlüğü

## Kapı B – Kurumsal canlı yayın (ayrı onay)
Aşağıdakiler formda cevapsız veya resmi birim işidir. Kapı A kapanmış olsa da bunlar bitmeden canlı başvuru açılmaz.
- [ ] Pilot birim adı (md. 21 “Üni”) ve bölüm/komisyon başkanı irtibatı (md. 27)
- [ ] Giriş yöntemi BT’den (md. 43 boş); SMTP (md. 46 boş)
- [ ] Barındırma BARÜ Bilgi İşlem teyidi (md. 44 boş; md. 25 gerçek veriyi BARÜ sunucusuna bağlar)
- [ ] OCR yeri (md. 45 boş; mevcut yerel OCR kararı teyit bekler)
- [ ] Prod verisinin geliştirme ortamına kopyalanmaması yazılı teyit (md. 48 boş)
- [ ] Model yolu, dış veri zamanı, bütçe (md. 35–37 boş) + hukuk/sözleşme
- [ ] KVKK metinleri hukuk müşaviri / KVKK Komisyonu onayı (md. 29)
- [ ] Saklama süresi Öğrenci İşleri/hukuk (md. 32); log süresi BT/hukuk (md. 33)
- [ ] Veri sorumlusu: md. 28 akademik işareti hukukça teyit edilmeden rol değişmez
- [ ] Resmî dosya / sistem kopyası ayrımı işletilir (md. 34)
- [ ] KVKK: aydınlatma yayında, silme talebi, saklama süresi dolunca otomatik temizlik
- [ ] Kullanım şartları, gizlilik, çerez bildirimi
- [ ] CI/CD staging → onay → prod; geri alma. Mavi/yeşil canlı yayın ölçeğinde
- [ ] Durum sayfası, destek kanalı, SSS
- [ ] Komisyon eğitimi; yayın sonrası izleme
- [ ] `/yayin-oncesi` yalnız Kapı B için; Kapı A teslim kontrol listesi ayrı

## Bitti Tanımı
- [ ] Kapı A: demo çalışıyor, rapor ve ölçüm teslim paketinde, gerçek veri ve canlı başvuru yok
- [ ] Kapı B maddeleri “bekliyor” olarak durur; boş form cevapları tamamlanmış gibi işaretlenmez
