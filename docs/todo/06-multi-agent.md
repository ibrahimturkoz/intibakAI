# Faz 06 – Multi-Agent Karar Motoru
Kaynak: `docs/urun/hoca-gorusmesi.md`. Bu faz **sentetik veriyle** ilerler (md. 7). AI yalnızca öneri üretir; nihai karar her zaman komisyondadır (md. 3).

## Kapsam
- [ ] Başvuru türleri: ders muafiyeti + DGS + yatay geçiş (md. 6). Lisansüstü varsayılan akışa alınmaz; md. 5 A ve B birlikte işaretli, netleşince ayrı iş
- [ ] Kural kaynağı: yürürlükteki güncel metin, sürümlü tablo (md. 8) — `docs/mevzuat/intibak-kurallari.yaml` güncel metinle karşılaştırılıp gerekirse sürüm artar
- [ ] LangGraph akışı: Parser → Matcher → Policy → Özet; durum diyagramı. Çıktı her zaman `öneri` + `komisyon kararı bekleniyor`

## Ajan sözleşmesi
- [ ] Her ajan için yapılandırılmış çıktı şeması + doğrulama; geçersizse tekrar dene (max N)
- [ ] Matcher: uyum skoru + gerekçe + kaynak (belge/sayfa); kaynaksız iddia reddedilir
- [ ] Ders adı birebir aynı olmak zorunda değil; içerik uyumu esas (md. 17)
- [ ] İçerik uyumu üç sinyalle önerilir: haftalık konu başlıkları, öğrenme çıktıları/kazanımlar, konu + AKTS/saat (md. 16). Tek benzerlik skoru yeterli sayılmaz
- [ ] Belirsiz eşlemede karar yok: çıktı `komisyona bırak` (md. 20)
- [ ] Yabancı dilde onaylı Türkçe içerik yoksa: `eksik evrak / elle kontrol` işaretle, ön incelemeyi yine çalıştır, kararı komisyona bırak; başvuruyu durdurma (md. 18 B+C)

## Policy (deterministik; eşik LLM’e bırakılmaz)
- [ ] Yürürlükteki tablodaki varsayılanlar öneri hesabında kullanılır: AKTS tavanı, içerik eşiği, AKTS farkı, asgari not. Md. 10–12 şık işaretlemedi; komisyon/YK parantezi var. Sistem bu değerleri **öneri** olarak hesaplar, kesin hüküm yazmaz
- [ ] %50 AKTS tavanı aşımı veya istisna adayı ayrıca işaretlenir; komisyon/YK istisnası kayıt altına alınır (md. 9)
- [ ] md. 5/8: yazılı komisyon yorumu yok; satır boş. Yorum gelene kadar bu madde `needs_human` / komisyona bırak (md. 13)
- [ ] Birleştirme: varsayılan en fazla 2 kaynak; komisyon kararıyla 2’den fazla birleştirme desteklenir ve gerekçe zorunlu (md. 14)
- [ ] Bir kaynak ders, komisyon gerekçesiyle birden fazla hedefe sayılabilir; gerekçesiz çoklu sayım reddedilir (md. 15)
- [ ] Not dönüşümü: YÖK + üniversite tabloları (md. 19 el yazısı). Ham not, kullanılan tablo ve dönüşmüş not birlikte gösterilir. Tablo seçimi komisyona görünür

## RAG sınırı (Faz 05 üstüne)
- [ ] Öğrenci yüklemesi yalnız o başvuru için; eğitim yok, yayın yok, RAG’e eklenmez (md. 40–41)
- [ ] İndeks: izinli/kamuya açık BARÜ içeriği + kamuya açık mevzuat. Md. 39 soru işaretli; fakülte izni netleşmeden kapalı paket alınmaz

## Güvenlik, maliyet, iz
- [ ] Prompt injection savunması: belge = veri bölümü; sistem talimatı ayrı; araç yetkisi minimum
- [ ] Prompt’lar sürümlü dosyalarda; model adı config’ten. Md. 35–38 boş: geliştirme mock/yerel; gerçek dış model hukuk + sözleşme olmadan açılmaz
- [ ] Zaman aşımı, retry (jitter), devre kesici, günlük maliyet limiti, model katmanlama
- [ ] İzlenebilirlik: girdi/çıktı/prompt/kural sürümü; kişisel veri maskeli
- [ ] Eval hattı: sentetik altın set → doğruluk, tutarlılık, halüsinasyon; CI regresyon eşiği. Gerçek golden set Faz 11
- [ ] Aynı girdi → aynı çıktı (düşük sıcaklık, determinizm testi)

## Bitti Tanımı
- [ ] Sentetik eval raporu hedefleri karşıladı; injection test seti geçti
- [ ] Muafiyet, DGS ve yatay geçiş için en az birer sentetik senaryo `öneri` üretir; hiçbiri nihai karar yazmaz
- [ ] Belirsiz eşleme, md. 5/8 ve eksik Türkçe içerik senaryoları `komisyona bırak` döner
