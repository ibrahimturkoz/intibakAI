# Maliyet tahmini – başvuru başına

Tarih: 2026-12-23. Fiyatlar kamuya açık liste; sözleşme fiyatı farklı olabilir. Kur: hesap USD; TL için güncel kur ayrıca uygulanır.

## Varsayımlar (1 başvuru)
- 8 sayfa belge (transkript + içerik özeti).
- OCR: Azure Document Intelligence Layout, 10 USD / 1000 sayfa → 0,08 USD. Yalnızca Read: 1,50 USD / 1000 sayfa → 0,012 USD.
- LLM: ~40k giriş + 4k çıkış token (çıkarma + eşleme + gerekçe; kaba).
- Gömme/RAG: ihmal edilebilir (~0,01 USD altı) veya yerel.
- İnsan süresi maliyete dahil değil.

## LLM birim fiyat (liste, 2026-12)
| Model | Giriş / 1M | Çıkış / 1M | 40k+4k tahmini |
|---|---|---|---|
| claude-sonnet-5-6 | 2 USD | 10 USD | 0,12 USD |
| gpt-5.6-terra | 2 USD | 12 USD | 0,13 USD |
| Azure gpt-5.6 EU (liste) | 4,40 USD | 22 USD | 0,26 USD |
| claude-haiku-5-5 (ucuz yol) | 0,10 USD | 0,50 USD | 0,006 USD |

Kaynak: Anthropic model sayfası; OpenAI/Azure fiyat özetleri (2026-12). Model kimliği config’ten okunur.

## Başvuru başı değişken maliyet (Layout OCR + Sonnet)
0,08 + 0,12 ≈ **0,20 USD**. Haiku ile ≈ 0,09 USD. Azure EU GPT-5.6 ile ≈ 0,34 USD.

## Altyapı (aylık, kaba pilot)
| Kalem | Aralık |
|---|---|
| Uygulama + API + Postgres + Redis + Qdrant (küçük VM/yönetilen) | 80–250 USD |
| Nesne depolama + yedek | 5–20 USD |
| İzleme | 0–30 USD |

100 başvuru/ay ve 150 USD sabit: sabit pay ≈ 1,50 USD/başvuru. Toplam kabaca **1,70–2,00 USD/başvuru** (pilot ölçek). Hacim artınca sabit pay düşer.

Yerel model: API ücreti düşer; GPU sabit maliyeti ayrıca hesaplanır. Ölçüm öncesi bütçe taahhüdü yok.
