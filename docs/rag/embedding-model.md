# Embedding modeli (Faz 05)

Karar (2026-12-27): yerel **`BAAI/bge-m3`**, BARÜ sunucularında. Ham izlence metni yurt dışına çıkmaz (karar 8).

| Alan | Değer |
|---|---|
| Sağlayıcı | `EMBEDDING_PROVIDER=bge_m3` (geliştirme/test: `mock`) |
| Model | `BAAI/bge-m3` |
| Sürüm | `EMBEDDING_MODEL_REVISION=5617a9f61b028005a4858fdac845db406aefb181` |
| Boyut | 1024, cosine |
| Çıktı | dense + lexical sparse (hibrit arama) |
| Lisans | MIT |
| Reranker (deneme, varsayılan kapalı) | `BAAI/bge-reranker-v2-m3` @ `953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e` |

Üretim `mock` ve boş revision kabul etmez. Model değişince koleksiyon adı değişir; yeniden indeksleme: `docs/rag/reindex.md`.

Kurulum (indeksleyici imajı): `uv sync --package intibak-api --extra ml`.

Windows geliştirme: `PYTHONUTF8=1` (Türkçe kod sayfası `tokenizer.json` açılışını bozar). Bozuk HF indirmesinde `HF_HUB_DISABLE_XET=1` ile yeniden çek.
