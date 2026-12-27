# Toplu indeksleme ve yeniden indeksleme

Kaynak: yalnızca katalog `syllabi` satırları. Öğrenci başvuru belgesi Qdrant'a yazılmaz.

## Toplu iş

```
cd apps/api
uv run python -m intibak_api.rag.cli ensure
uv run python -m intibak_api.rag.cli index
```

Embedding önbelleği içerik hash'i + model + revision ile Redis'tedir (`intibak:emb:...`). Aynı parça yeniden hesaplanmaz.

## Model veya chunker değişince

1. Yeni `EMBEDDING_MODEL_REVISION` (veya `CHUNKER_VERSION`) sabitle.
2. `uv run python -m intibak_api.rag.cli reindex` — yeni koleksiyon yazılır, alias değişmez.
3. `uv run python -m intibak_api.rag.evaluate --golden ../../docs/urun/rag-golden-sentetik.json`
4. recall@5 ≥ 0.80 ise `uv run python -m intibak_api.rag.cli swap-alias`
5. Eski koleksiyonu 7 gün tut, sonra sil.

Canlı arama her zaman `RAG_COLLECTION_ALIAS=syllabus_chunks` üzerinden gider.
