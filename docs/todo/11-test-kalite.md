# Faz 11 – Test & Kalite (her fazda sürer)
Kaynak: `docs/urun/hoca-gorusmesi.md`. Şimdi sentetik devam (md. 7). Gerçek veri: önce 10–20 anonim örnek (md. 22), pilot hedefi 1 fakülte / 50 geçmiş başvuru (md. 4), golden set en az 50 kayıt (md. 26). İrtibat: bölüm/komisyon başkanı (md. 27). Fakülte adı üniversiteye bırakıldı (md. 21, el yazısı “Üni”).

## Sürekli test
- [ ] Birim testleri (kural motoru, AKTS hesabı, not dönüşümü YÖK+üniversite tablosu, birleştirme ve çoklu hedef kuralları)
- [ ] Entegrasyon testleri (API + DB + kuyruk)
- [ ] Yetki matrisi testleri (rol × endpoint)
- [ ] E2E: sentetik başvuru → öneri → komisyon kararı → rapor. AI çıktısı karar kaydı oluşturmaz (md. 3)
- [ ] Senaryo seti: muafiyet, DGS, yatay geçiş (md. 6). Lisansüstü, md. 5 netleşmeden golden sete girmez
- [ ] Kural senaryoları: %50 istisna işareti, belirsiz eşlemede komisyona bırak, md. 5/8 komisyona bırak, eksik Türkçe içerikte eksik evrak + ön inceleme (md. 9, 13, 18, 20)
- [ ] AI değerlendirme: sentetik sette doğruluk, tutarlılık, halüsinasyon, kaynaksız iddia (Faz 06)
- [ ] Zararlı girdi: bozuk PDF, dev dosya, injection, Unicode hileleri
- [ ] Erişilebilirlik (axe) ve görsel regresyon (Faz 07 ekranları gelince)
- [ ] Kapsam raporu CI’da; eşik altında build düşer
- [ ] Hata bütçesi ve bilinen sorunlar listesi

## Ölçüm sırası
- [ ] Md. 49 boş: `docs/urun/basari-metrikleri.md` listesi korunur (OCR, eşleme F1, öneri–karar uyumu, kural ihlali, süre). Kısaltma yok
- [ ] Md. 50–51 boş: hedef yüzde ölçülmeden yazılmaz. OCR için gerçek anonim transkript, örnek gelince kullanılır; sentetik koşu ayrı raporlanır
- [ ] Aşama A — sentetik: motor ve arayüz regresyonu. Doğruluk iddiası yok
- [ ] Aşama B — 10–20 anonim geçmiş başvuru: ilk gerçek ölçüm. Anonimleştirmeyi BARÜ yapar (md. 23, soru işaretli teyit). Veri yalnız BARÜ ortamında işlenir (md. 25)
- [ ] Aşama C — 1 fakülte, 50 geçmiş başvuru ve golden set ≥ 50: teslim ölçümü (md. 2, 4, 26)
- [ ] Pilot, canlı başvuruya bağlanmaz. Md. 55 boş; geçmiş dosyada paralel bakış. Komisyon isterse öneriyi görür, resmi karar süreci değişmez (md. 3)
- [ ] Kullanılabilirlik: md. 53 boş. Komisyon denemesi Faz 07 bitti tanımına bağlı; sayı netleşmeden 5 kişi şartı yazılmaz

## Bitti Tanımı
- [ ] Teslim paketinde ölçüm sonuçları var: en az Aşama A; gerçek veri geldiyse B, hedefe ulaşıldıysa C
- [ ] Raporda n, kural sürümü, model kimliği; ölçülmemiş yüzde yok
