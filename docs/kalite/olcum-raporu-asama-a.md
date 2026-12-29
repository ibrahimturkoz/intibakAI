# Faz 11 ölçüm raporu — Aşama A (sentetik)

Bu rapor yalnızca sentetik veriyle yapılan regresyon koşusudur. Gerçek başvurular için doğruluk iddiası içermez ve pilot ölçümü yerine geçmez.

- Tarih: 2026-12-29
- Kural sürümü: `1.0.1`
- Model kimliği: `mock/mock-local` (prompt `v1`)
- n başvuru (motor eval): 7, n ders: 7
- n senaryo: 10, n ders: 10
- Komut: `uv run --directory apps/api python -m intibak_api.quality.measurement`

## Aşamalar

| Aşama | Durum | Kapsam | Not |
|---|---|---|---|
| A | tamamlandı | sentetik motor ve arayüz regresyonu | — |
| B | bekliyor | 10-20 anonim geçmiş başvuru | md. 23 BARÜ anonimleştirme teyidi ve anonim paket bekleniyor |
| C | bekliyor | 1 fakülte, 50 başvuru, golden set ≥ 50 | Aşama B tamamlanmadan başlatılmaz |

## Motor regresyonu (sentetik)

| Kontrol | Sonuç |
|---|---|
| Beklenen sentetik öneriyle eşleşen vaka | 7/7 |
| Tutarsız çıktı veren vaka | 0/7 |
| Uydurma ders veya kural | 0 |
| Kaynaksız iddia | 0 |
| Kural ihlali | 0 |
| Nihai karar yazan çıktı | 0 |
| Enjeksiyon hatası | 0 |
| Senaryo seti sapması | 0/10 |

## Alan çıkarımı (sentetik, ayrı koşu)

- Çıkarıcı: `transcript-v1`, mod: metin katmanı
- n belge: 5, n ders: 18
- Eksik satır: 0, fazla satır: 0
- Taranmış OCR: ölçülecek
- Gerçek anonim transkript: ölçülecek (örnek gelince)

| Alan | Eşleşen | Toplam |
|---|---|---|
| course_code | 18 | 18 |
| course_name | 18 | 18 |
| ects | 18 | 18 |
| grade | 18 | 18 |

## Arayüz regresyonu

- Ekran yapısı ve erişilebilirlik: `apps/web/src/test/screens.axe.test.tsx`
- Etkileşim akışları: `apps/web/src/test/flows.test.tsx`
- Tarayıcıda kontrast, yerleşim ve stil: `apps/web/e2e/screens.spec.ts`

## Başarı metrikleri

Liste `docs/urun/basari-metrikleri.md` ile aynıdır. Hedef yüzde yazılmamıştır.

| Metrik | Sentetik koşu | Gerçek ölçüm |
|---|---|---|
| OCR karakter hata oranı (CER) | ölçülecek | ölçülecek |
| OCR alan doğruluğu | Sentetik metin katmanı: 72/72 alan eşleşti (n=5 belge). Taranmış OCR: ölçülecek | ölçülecek |
| Ders eşleme F1 | ölçülecek | ölçülecek |
| Öneri–karar uyumu | ölçülecek | ölçülecek |
| Kural ihlali | Sentetik regresyon: 0 ihlal (n=7 başvuru) | ölçülecek |
| İnsan değiştirme oranı | ölçülecek | ölçülecek |
| İşlem süresi | ölçülecek | ölçülecek |
| Komisyon süresi | ölçülecek | ölçülecek |
| Kullanılabilirlik | ölçülecek | ölçülecek |
