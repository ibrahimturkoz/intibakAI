# OCR / alan çıkarım doğruluğu – ölçüm kaydı

Yöntem: `docs/urun/basari-metrikleri.md` → "OCR alan doğruluğu" (ders kodu, ad, AKTS, not; alan bazlı exact match, normalize: boşluk/büyük-küçük harf, kodda `-`/boşluk).

Komut:

```
cd apps/api
uv run python -m intibak_api.documents.evaluate --golden ../../docs/urun/ocr-golden-sentetik.json            # metin katmanı
uv run python -m intibak_api.documents.evaluate --golden ../../docs/urun/ocr-golden-sentetik.json --scanned  # OCR (worker imajında, Tesseract gerekir)
```

Gerçek belgeler için golden JSON'da `"file": "<göreli yol>"` verilir; `lines` yerine dosya okunur.

## Pilot ölçümü

**Bekliyor: pilot verisi** (Faz 00 → pilot fakültesi + golden set). Ölçülmeden yüzde yazılmaz.

## Sentetik kontrol koşusu (pilot yerine geçmez)

Bu koşu yalnızca aracın ve ayrıştırıcının çalıştığını gösterir. Sentetik satırlar ayrıştırıcının beklediği biçimde ve metin katmanlıdır. Gerçek transkript zorluğunu (çok sütunlu tablo, tarama, el yazısı) **temsil etmez**.

- Tarih: 2026-12-24
- Altın set: `ocr-golden-sentetik.json` (metin katmanı)
- Çıkarıcı: `transcript-v1`, LLM: `mock/mock-local` (kural tabanlı ayrıştırıcıya düşer)
- n belge: 5, n ders: 18
- Belge başına doğruluk min/max: 1.000 / 1.000
- Eksik satır: 0, fazla satır: 0

| Alan        | Doğru | Toplam | Doğruluk  |
| ----------- | ----- | ------ | --------- |
| course_code | 18    | 18     | 1.000     |
| course_name | 18    | 18     | 1.000     |
| ects        | 18    | 18     | 1.000     |
| grade       | 18    | 18     | 1.000     |
| **toplam**  |       |        | **1.000** |

Bulgu: ilk koşu 17/18 verdi. `PIIRedactor` etiketli-isim deseni satır sonunu geçip sonraki satırdaki ders kodunu maskeliyordu; düzeltildi (`fix(llm): keep labeled-name redaction on a single line`).

`--scanned` (OCR) koşusu bu geliştirme makinesinde yapılmadı (Tesseract yok); worker imajında koşulup buraya eklenecek.
