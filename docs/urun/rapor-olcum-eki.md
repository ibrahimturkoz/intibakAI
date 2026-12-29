# Rapor ölçüm eki (Faz 08)

Durum: sentetik kayıt + gerçek ölçüm bekliyor. Md. 49 boş.  
Kaynak liste kısaltılmaz: `docs/urun/basari-metrikleri.md`.

Örnekler sentetiktir. Anonim gerçek vaka, veri izni gelmeden eklenmez.  
Ölçülmemiş yüzde yazılmaz. Eksik ölçüm: **ölçülecek**.

| Metrik | Sentetik durum | Gerçek ölçüm |
|---|---|---|
| OCR karakter hata oranı (CER) | ölçülecek | gerçek ölçüm bekliyor |
| OCR alan doğruluğu | Sentetik metin katmanı: n=5 belge, n=18 ders; her alan 18/18 (`ocr-dogruluk-olcumu.md`). Pilot yerine geçmez. Taranmış OCR ölçülecek. | gerçek ölçüm bekliyor |
| Ders eşleme F1 | ölçülecek | gerçek ölçüm bekliyor |
| Öneri–karar uyumu | ölçülecek | gerçek ölçüm bekliyor |
| Kural ihlali | Sentetik eval kapısı: ihlal 0 (`multi-agent-eval.md`). Doğruluk yüzdesi yazılmaz. | gerçek ölçüm bekliyor |
| İnsan değiştirme oranı | ölçülecek | gerçek ölçüm bekliyor |
| İşlem süresi | ölçülecek | gerçek ölçüm bekliyor |
| Komisyon süresi | ölçülecek | gerçek ölçüm bekliyor |
| Kullanılabilirlik | ölçülecek | gerçek ölçüm bekliyor |

RAG recall kaydı ayrı dosyadadır (`rag-recall-olcumu.md`); bu ek başarı listesini daraltmaz.

## İkinci ölçüm
Gerçek 10–20 örnek gelince **aynı şablonla** ikinci ölçüm eklenir (Faz 11). Bu satır o veri gelmeden doldurulmaz.
