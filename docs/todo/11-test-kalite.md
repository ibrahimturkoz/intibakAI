# Faz 11 – Test & Kalite (her fazda sürer)
Kaynak: `docs/urun/hoca-gorusmesi.md`. Şimdi sentetik devam (md. 7). Gerçek veri: önce 10–20 anonim örnek (md. 22), pilot hedefi 1 fakülte / 50 geçmiş başvuru (md. 4), golden set en az 50 kayıt (md. 26). İrtibat: bölüm/komisyon başkanı (md. 27). Fakülte adı üniversiteye bırakıldı (md. 21, el yazısı “Üni”).

## Sürekli test
- [x] Birim testleri (kural motoru, AKTS hesabı, not dönüşümü YÖK+üniversite tablosu, birleştirme ve çoklu hedef kuralları) — `apps/api/tests/test_policy_unit.py`
- [x] Entegrasyon testleri (API + DB + kuyruk) — `apps/api/tests/test_integration_queue.py`
- [x] Yetki matrisi testleri (rol × endpoint) — `apps/api/tests/test_authz_matrix.py`
- [x] E2E: sentetik başvuru → öneri → komisyon kararı → rapor. AI çıktısı karar kaydı oluşturmaz (md. 3) — `apps/api/tests/test_e2e_flow.py`
- [x] Senaryo seti: muafiyet, DGS, yatay geçiş (md. 6). Lisansüstü, md. 5 netleşmeden golden sete girmez — `docs/kalite/senaryo-seti.json`
- [x] Kural senaryoları: %50 istisna işareti, belirsiz eşlemede komisyona bırak, md. 5/8 komisyona bırak, eksik Türkçe içerikte eksik evrak + ön inceleme (md. 9, 13, 18, 20) — `apps/api/tests/test_scenarios.py`
- [x] AI değerlendirme: sentetik sette doğruluk, tutarlılık, halüsinasyon, kaynaksız iddia (Faz 06) — `apps/api/tests/test_ai_evaluation.py`; doğruluk yalnızca sentetik beklentiyle eşleşme sayısıdır
- [x] Zararlı girdi: bozuk PDF, dev dosya, injection, Unicode hileleri — `apps/api/tests/test_hostile_input.py`
- [x] Erişilebilirlik (axe) ve görsel regresyon (Faz 07 ekranları gelince) — `apps/web/src/test/screens.axe.test.tsx`, `apps/web/e2e/screens.spec.ts`
- [x] Kapsam raporu CI’da; eşik altında build düşer — `.github/workflows/ci.yml`; eşikler `apps/api/pyproject.toml` ve `apps/web/vitest.config.mts`
- [x] Hata bütçesi ve bilinen sorunlar listesi — `docs/kalite/hata-butcesi-bilinen-sorunlar.md`

## Ölçüm sırası
- [x] Md. 49 boş: `docs/urun/basari-metrikleri.md` listesi korunur (OCR, eşleme F1, öneri–karar uyumu, kural ihlali, süre). Kısaltma yok — `apps/api/tests/test_measurement.py` listeyi denetler
- [x] Md. 50–51 boş: hedef yüzde ölçülmeden yazılmaz. OCR için gerçek anonim transkript, örnek gelince kullanılır; sentetik koşu ayrı raporlanır — eksikler `ölçülecek`; gerçek OCR ölçümü Aşama B'yi bekler
- [x] Aşama A — sentetik: motor ve arayüz regresyonu. Doğruluk iddiası yok — `docs/kalite/olcum-raporu-asama-a.md`
- [ ] Aşama B — 10–20 anonim geçmiş başvuru: ilk gerçek ölçüm. Anonimleştirmeyi BARÜ yapar (md. 23, soru işaretli teyit). Veri yalnız BARÜ ortamında işlenir (md. 25) — **bekliyor**: md. 23 teyidi ve anonim paket yok. İskelet: `apps/api/intibak_api/quality/measurement.py`
- [ ] Aşama C — 1 fakülte, 50 geçmiş başvuru ve golden set ≥ 50: teslim ölçümü (md. 2, 4, 26) — **bekliyor**: Aşama B tamamlanmadan başlatılmaz
- [ ] Pilot, canlı başvuruya bağlanmaz. Md. 55 boş; geçmiş dosyada paralel bakış. Komisyon isterse öneriyi görür, resmi karar süreci değişmez (md. 3) — **demo kararı**: bağlantı yok, yalnızca sentetik demo. `docs/kalite/acik-kararlar-taslak.md`
- [ ] Kullanılabilirlik: md. 53 boş. Komisyon denemesi Faz 07 bitti tanımına bağlı; sayı netleşmeden 5 kişi şartı yazılmaz — **demo kararı**: ayrı test yok, sunumda hoca geri bildirimi alınır. `docs/kalite/acik-kararlar-taslak.md`

## Bitti Tanımı
- [x] Teslim paketinde ölçüm sonuçları var: en az Aşama A; gerçek veri geldiyse B, hedefe ulaşıldıysa C — `docs/kalite/olcum-raporu-asama-a.md`
- [x] Raporda n, kural sürümü, model kimliği; ölçülmemiş yüzde yok — `apps/api/tests/test_measurement.py`
