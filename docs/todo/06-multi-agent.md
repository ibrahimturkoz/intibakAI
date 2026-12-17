# Faz 06 – Multi-Agent Karar Motoru
- [ ] LangGraph akışı: Parser → Matcher → Policy → Özet; durum diyagramı dokümante
- [ ] Her ajan için **yapılandırılmış çıktı şeması** + doğrulama; geçersizse tekrar dene (max N)
- [ ] Matcher: uyum skoru + **gerekçe + kaynak (belge/sayfa)**; kaynaksız iddia reddedilir
- [ ] Policy: kurallar **koddan/veriden** (sürümlü kural tablosu), LLM'e bırakılmaz. AKTS farkı, geçme notu deterministik hesap
- [ ] Prompt injection savunması: belge = veri bölümü; sistem talimatı ayrı; araç yetkisi minimum
- [ ] Prompt'lar sürümlü dosyalarda; model adı config'ten
- [ ] Zaman aşımı, retry (jitter), devre kesici, günlük maliyet limiti, model katmanlama
- [ ] İzlenebilirlik: her kararın girdi/çıktı/prompt sürümü kaydı (kişisel veri maskeli)
- [ ] **Eval hattı:** altın set → doğruluk, tutarlılık, halüsinasyon oranı; CI'da regresyon eşiği
- [ ] Belirsiz durumda "komisyona bırak" çıktısı (zorla karar verme)
- [ ] Adil/tutarlı karar kontrolü: aynı girdi → aynı çıktı (sıcaklık düşük, determinizm testi)
## Bitti Tanımı
- [ ] Eval raporu hedefleri karşıladı; injection test seti (zararlı PDF metinleri) geçti
