# Faz 08 – Rapor, Ölçüm Çıktısı
Kaynak: `docs/urun/hoca-gorusmesi.md`. Zorunlu teslim: demo + yazılı rapor + ölçüm sonuçları (md. 2). Resmî çıktı türü (md. 54) ve rapor dili (md. 56–57) formda boş.

## Rapor içeriği
- [x] Şablon: kurum başlığı, başvuru türü (muafiyet / DGS / yatay geçiş), ders eşleşme tablosu, gerekçeler, kullanılan kural sürümü, **komisyon kararı** — BARÜ başlığı, tür, tablo, kural sürümü ve komisyon sütunu raporda.
- [x] Her satırda “AI önerisi” ile “komisyon kararı” ayrı durur (md. 3). Öneri, karar gibi yazılmaz — Ayrı alan/sütun; etiketler eşitlenmez.
- [x] İstisna, 2’den fazla birleştirme ve çoklu hedef sayımı varsa komisyon gerekçesi raporda yer alır (md. 9, 14, 15) — ects_cap / merge / multi_target gerekçeleri yazılır.
- [x] Ham not, kullanılan YÖK/üniversite tablosu ve dönüşmüş not birlikte yazılır (md. 19) — PDF ve Excel’de üçü birlikte.
- [x] Ölçülmemiş yüzde yok. Md. 50 ve 56 boş: hedef yüzde yazılmaz; ölçülmeyen metrik “ölçülecek” kalır — Yasak dil ve ölçülmemiş iddia raporda reddedilir.
- [x] Rapordaki örnekler sentetik. Md. 57 boş; anonim gerçek vaka, veri izni gelmeden rapora konmaz — Yalnız `synth*` başvurular; PII yok.
- [x] “Ön inceleme yükü azalır” dili kullanılabilir; “iş yükü sıfır” veya ölçülmemiş hız iddiası yok — Yardımcı dil var; sıfır iş yükü / hız iddiası yok.

## Bütünlük ve doğrulama
- [x] Karekodlu PDF, md. 54 boş olduğu için mühendislik hedefi olarak durur; kurum “yalnız ekran/Excel” derse bu madde yeniden açılır — QR’lı PDF + Excel üretildi; md. 54 hâlâ açık.
- [x] Karekod → herkese açık doğrulama sayfası (yalnız rapor ID + hash + durum; kişisel veri yok) — `/dogrula/{id}` ve `/public/reports/{id}`.
- [x] SHA-256 hash + sunucu imzası. Kurum imzası / e-imza md. 54’te seçilmedi; entegrasyon kapısı açık, bu fazın bitti şartı değil — HMAC sunucu imzası var; e-imza kapalı.
- [x] Sürüm/iptal: karar değişirse eski rapor geçersiz — Karar/istisna/geri alma eski kopyayı `iptal` eder.
- [x] PDF üretimi worker’da; PDF/A ve erişilebilir etiketleme — `process_report`; Lang/MarkInfo/StructTree/OutputIntent. Geliştirmede worker yoksa satır içi üretim.
- [x] Rapor indirme yetkisi ve audit log — RBAC + `report.requested` / `report.downloaded`.
- [x] Komisyon için Excel dışa aktarım (karar tablosu) — Ayrı AI önerisi ve komisyon kararı sütunları.

## Saklama ayrımı
- [x] Sistem rapor kopyası, resmî öğrenci dosyasından ayrıdır. Resmî dosya YÖD-0006’da kalır; sistem kopyası daha kısa sürede silinir (md. 34). Gün sayısı Öğrenci İşleri/hukuk yazana kadar config’te taslak kalır (md. 32) — `system-copies/`; `REPORT_COPY_RETENTION_DAYS` boş, otomatik silme kapalı.

## Ölçüm eki (teslim paketi)
- [x] Raporun ölçüm eki: OCR/eşleme/öneri–karar için o ana kadarki sentetik sonuç + “gerçek ölçüm bekliyor”. Md. 49 boş; mevcut `docs/urun/basari-metrikleri.md` listesi kısaltılmaz — `docs/urun/rapor-olcum-eki.md`; 9 metrik duruyor.
- [x] Gerçek 10–20 örnek gelince aynı şablonla ikinci ölçüm eklenir (Faz 11) — Şablonda ikinci ölçüm satırı var; veri gelmeden doldurulmaz.

## Bitti Tanımı
- [x] Sentetik karardan rapor üretilir; AI önerisi komisyon kararı gibi görünmez — Demo: sentetik karardan PDF/Excel; öneri ve karar ayrı.
- [x] Karekod doğrulaması çalışıyorsa kurcalanmış PDF doğrulamadan geçmez. Karekod kapsam dışı bırakılırsa yerine seçilen çıktının bütünlük kontrolü yazılır — Kurcalanan PDF `gecersiz`; özgün kopya `gecerli`.
