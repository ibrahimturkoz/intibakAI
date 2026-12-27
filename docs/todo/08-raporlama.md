# Faz 08 – Rapor, Ölçüm Çıktısı
Kaynak: `docs/urun/hoca-gorusmesi.md`. Zorunlu teslim: demo + yazılı rapor + ölçüm sonuçları (md. 2). Resmî çıktı türü (md. 54) ve rapor dili (md. 56–57) formda boş.

## Rapor içeriği
- [ ] Şablon: kurum başlığı, başvuru türü (muafiyet / DGS / yatay geçiş), ders eşleşme tablosu, gerekçeler, kullanılan kural sürümü, **komisyon kararı**
- [ ] Her satırda “AI önerisi” ile “komisyon kararı” ayrı durur (md. 3). Öneri, karar gibi yazılmaz
- [ ] İstisna, 2’den fazla birleştirme ve çoklu hedef sayımı varsa komisyon gerekçesi raporda yer alır (md. 9, 14, 15)
- [ ] Ham not, kullanılan YÖK/üniversite tablosu ve dönüşmüş not birlikte yazılır (md. 19)
- [ ] Ölçülmemiş yüzde yok. Md. 50 ve 56 boş: hedef yüzde yazılmaz; ölçülmeyen metrik “ölçülecek” kalır
- [ ] Rapordaki örnekler sentetik. Md. 57 boş; anonim gerçek vaka, veri izni gelmeden rapora konmaz
- [ ] “Ön inceleme yükü azalır” dili kullanılabilir; “iş yükü sıfır” veya ölçülmemiş hız iddiası yok

## Bütünlük ve doğrulama
- [ ] Karekodlu PDF, md. 54 boş olduğu için mühendislik hedefi olarak durur; kurum “yalnız ekran/Excel” derse bu madde yeniden açılır
- [ ] Karekod → herkese açık doğrulama sayfası (yalnız rapor ID + hash + durum; kişisel veri yok)
- [ ] SHA-256 hash + sunucu imzası. Kurum imzası / e-imza md. 54’te seçilmedi; entegrasyon kapısı açık, bu fazın bitti şartı değil
- [ ] Sürüm/iptal: karar değişirse eski rapor geçersiz
- [ ] PDF üretimi worker’da; PDF/A ve erişilebilir etiketleme
- [ ] Rapor indirme yetkisi ve audit log
- [ ] Komisyon için Excel dışa aktarım (karar tablosu)

## Saklama ayrımı
- [ ] Sistem rapor kopyası, resmî öğrenci dosyasından ayrıdır. Resmî dosya YÖD-0006’da kalır; sistem kopyası daha kısa sürede silinir (md. 34). Gün sayısı Öğrenci İşleri/hukuk yazana kadar config’te taslak kalır (md. 32)

## Ölçüm eki (teslim paketi)
- [ ] Raporun ölçüm eki: OCR/eşleme/öneri–karar için o ana kadarki sentetik sonuç + “gerçek ölçüm bekliyor”. Md. 49 boş; mevcut `docs/urun/basari-metrikleri.md` listesi kısaltılmaz
- [ ] Gerçek 10–20 örnek gelince aynı şablonla ikinci ölçüm eklenir (Faz 11)

## Bitti Tanımı
- [ ] Sentetik karardan rapor üretilir; AI önerisi komisyon kararı gibi görünmez
- [ ] Karekod doğrulaması çalışıyorsa kurcalanmış PDF doğrulamadan geçmez. Karekod kapsam dışı bırakılırsa yerine seçilen çıktının bütünlük kontrolü yazılır
