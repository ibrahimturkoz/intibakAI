# RAG recall@k – ölçüm kaydı

Hedef: sentetik altın sette **recall@5 ≥ 0.80**. Gerçek izlence seti gelince yeniden ölçülür. Sentetik sonuç pilot yerine geçmez.

Komut:

```
cd apps/api
$env:EMBEDDING_PROVIDER='bge_m3'; $env:PYTHONUTF8='1'
uv run python -m intibak_api.rag.evaluate --golden ../../docs/urun/rag-golden-sentetik.json
uv run python -m intibak_api.rag.evaluate --golden ../../docs/urun/rag-golden-sentetik.json --rerank
```

## Sentetik koşu (2026-12-27)

- Altın set: `rag-golden-sentetik.json` (6 izlence, 10 sorgu, 2 kurum)
- Model: `BAAI/bge-m3` @ `5617a9f61b028005a4858fdac845db406aefb181`, yerel CPU
- Hibrit: dense + sparse, RRF, kurum filtresi zorunlu
- recall@5 (rerank kapalı): **1.000** (10/10), tüm isabetler sıra 1
- recall@5 (rerank açık, deneme): **1.000** (10/10); q4 ve q7 sıra 2. Varsayılan kapalı kalır.
- İzolasyon: `test_rag_pipeline.py` kurum sızıntısı ve öğrenci belgesi indeks yasağı geçti

Gerçek BARÜ izlence seti yok; yukarıdaki yüzde yalnızca sentetik kontroldür.
