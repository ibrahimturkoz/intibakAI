# Başarı metrikleri ve ölçüm yöntemi

Durum: tanımlandı. Hedef yüzdeler **ölçülmeden yazılmaz**. Pilot + altın set sonrası doldurulur.

| Metrik | Tanım | Ölçüm | Payda |
|---|---|---|---|
| OCR karakter hata oranı (CER) | `1 - doğru karakter / referans karakter` | Altın sette elle doğrulanmış transkript metni vs OCR | Karakter |
| OCR alan doğruluğu | Ders kodu, ad, AKTS, not alanlarının tam eşleşmesi | Alan bazlı exact match | Alan |
| Ders eşleme F1 | Sistemin önerdiği kaynak→hedef çiftleri vs komisyon | Precision, recall, F1 | Ders çifti |
| Öneri–karar uyumu | AI önerisi (muaf / değil / kısmi) ile YK/komisyon kararı | Uyum oranı; karışıklık matrisi | Ders talebi |
| Kural ihlali | Öneri, `intibak-kurallari.yaml` sert kuralını çiğniyor mu | İhlal sayısı / öneri | Öneri |
| İnsan değiştirme oranı | Komisyonun AI önerisini değiştirdiği talepler | Değişen / toplam | Talep |
| İşlem süresi | Yükleme bitişinden öneri hazır olana | p50, p95 saniye | Başvuru |
| Komisyon süresi | Başvuru tamamlanmasından komisyon kararına | Pilot öncesi/sonrası; nedensellik iddiası yok | Başvuru |
| Kullanılabilirlik | Görev tamamlama, hata, boş/yükleniyor durumları | Pilot gözlem + kısa anket | Oturum |

## Yöntem
1. Altın set dondurulur (`golden-set.md`); eğitim/ayar için kullanılmaz.
2. Aynı kural sürümü (`intibak-kurallari.yaml` `version`) tüm koşuda sabitlenir.
3. OCR ve eşleme ayrı raporlanır; uçtan uca uyum ayrıca verilir.
4. Sonuçlar: n, güven aralığı veya en azından min/max; “%99.2” gibi ölçülmemiş iddia yok.
5. AI çıktısı karar değildir; uyum, komisyon kararına göredir.

Rapor şablonu: tarih, kural sürümü, model kimliği (config), n başvuru, n ders, metrik tablosu.
