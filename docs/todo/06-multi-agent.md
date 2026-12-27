# Faz 06 – Multi-Agent Karar Motoru
Kaynak: `docs/urun/hoca-gorusmesi.md`. Bu faz **sentetik veriyle** ilerler (md. 7). AI yalnızca öneri üretir; nihai karar her zaman komisyondadır (md. 3).

## Kapsam
- [x] Başvuru türleri: ders muafiyeti + DGS + yatay geçiş (md. 6). Lisansüstü varsayılan akışa alınmaz; md. 5 A ve B birlikte işaretli, netleşince ayrı iş — `agents/scope.py`; `applications.application_type`; lisansüstü/master/phd reddedilir
- [x] Kural kaynağı: yürürlükteki güncel metin, sürümlü tablo (md. 8) — YAML `1.0.1`; `R-INT-YG-NOT` atfı md. 11/10; güncel BARÜ yönergesi 2023-2024 metniyle eşikler uyumlu
- [x] LangGraph akışı: Parser → Matcher → Policy → Özet; durum diyagramı. Çıktı her zaman `öneri` + `komisyon kararı bekleniyor` — `agents/graph.py`; `docs/agents/flow.md`

## Ajan sözleşmesi
- [x] Her ajan için yapılandırılmış çıktı şeması + doğrulama; geçersizse tekrar dene (max N) — `agents/schemas.py`, `validate.py`; N=3
- [x] Matcher: uyum skoru + gerekçe + kaynak (belge/sayfa); kaynaksız iddia reddedilir — `agents/match.py`
- [x] Ders adı birebir aynı olmak zorunda değil; içerik uyumu esas (md. 17)
- [x] İçerik uyumu üç sinyalle önerilir: haftalık konu başlıkları, öğrenme çıktıları/kazanımlar, konu + AKTS/saat (md. 16). Tek benzerlik skoru yeterli sayılmaz
- [x] Belirsiz eşlemede karar yok: çıktı `komisyona bırak` (md. 20) — eksik sinyal veya birleşik skor 0.70–0.80
- [x] Yabancı dilde onaylı Türkçe içerik yoksa: `eksik evrak / elle kontrol` işaretle, ön incelemeyi yine çalıştır, kararı komisyona bırak; başvuruyu durdurma (md. 18 B+C)

## Policy (deterministik; eşik LLM’e bırakılmaz)
- [x] Yürürlükteki tablodaki varsayılanlar öneri hesabında kullanılır: AKTS tavanı, içerik eşiği, AKTS farkı, asgari not. Md. 10–12 şık işaretlemedi; komisyon/YK parantezi var. Sistem bu değerleri **öneri** olarak hesaplar, kesin hüküm yazmaz — `agents/policy.py` YAML defaults
- [x] %50 AKTS tavanı aşımı veya istisna adayı ayrıca işaretlenir; komisyon/YK istisnası kayıt altına alınır (md. 9)
- [x] md. 5/8: yazılı komisyon yorumu yok; satır boş. Yorum gelene kadar bu madde `needs_human` / komisyona bırak (md. 13)
- [x] Birleştirme: varsayılan en fazla 2 kaynak; komisyon kararıyla 2’den fazla birleştirme desteklenir ve gerekçe zorunlu (md. 14)
- [x] Bir kaynak ders, komisyon gerekçesiyle birden fazla hedefe sayılabilir; gerekçesiz çoklu sayım reddedilir (md. 15)
- [x] Not dönüşümü: YÖK + üniversite tabloları (md. 19 el yazısı). Ham not, kullanılan tablo ve dönüşmüş not birlikte gösterilir. Tablo seçimi komisyona görünür — `agents/grade.py`

## RAG sınırı (Faz 05 üstüne)
- [x] Öğrenci yüklemesi yalnız o başvuru için; eğitim yok, yayın yok, RAG’e eklenmez (md. 40–41) — `agents/rag_boundary.py`
- [x] İndeks: izinli/kamuya açık BARÜ içeriği + kamuya açık mevzuat. Md. 39 soru işaretli; fakülte izni netleşmeden kapalı paket alınmaz

## Güvenlik, maliyet, iz
- [x] Prompt injection savunması: belge = veri bölümü; sistem talimatı ayrı; araç yetkisi minimum — `agents/injection.py`, `prompts.py`
- [x] Prompt’lar sürümlü dosyalarda; model adı config’ten. Md. 35–38 boş: geliştirme mock/yerel; gerçek dış model hukuk + sözleşme olmadan açılmaz — `prompts/v1/`; `LLM_EXTERNAL_ENABLED=false`
- [x] Zaman aşımı, retry (jitter), devre kesici, günlük maliyet limiti, model katmanlama — `agents/guard.py`; timeout 30s, maliyet limiti 0
- [x] İzlenebilirlik: girdi/çıktı/prompt/kural sürümü; kişisel veri maskeli — `agents/trace.py`
- [x] Eval hattı: sentetik altın set → doğruluk, tutarlılık, halüsinasyon; CI regresyon eşiği. Gerçek golden set Faz 11 — `agents/evaluate.py`; `docs/urun/multi-agent-eval.md`
- [x] Aynı girdi → aynı çıktı (düşük sıcaklık, determinizm testi) — `LLM_TEMPERATURE=0`

## Bitti Tanımı
- [x] Sentetik eval raporu hedefleri karşıladı; injection test seti geçti — kural ihlali 0, nihai karar 0, injection 0
- [x] Muafiyet, DGS ve yatay geçiş için en az birer sentetik senaryo `öneri` üretir; hiçbiri nihai karar yazmaz
- [x] Belirsiz eşleme, md. 5/8 ve eksik Türkçe içerik senaryoları `komisyona bırak` döner
