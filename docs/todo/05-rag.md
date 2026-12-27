# Faz 05 – Vektör DB & RAG
- [x] Syllabus parçalama stratejisi (hafta/konu/kazanım bazlı chunk + metadata)
- [x] Embedding modeli seçimi (Türkçe başarımı test edilecek; çok dilli model) ve sürüm kaydı — yerel `BAAI/bge-m3` @ `5617a9f6…`; `docs/rag/embedding-model.md`
- [x] Qdrant koleksiyon + payload indeksleri (kurum, bölüm, yıl, dil) — `rag/store.py`; alias `syllabus_chunks`
- [x] Hibrit arama (vektör + anahtar kelime) ve yeniden sıralama (reranker) denemesi — dense+sparse RRF; `bge-reranker-v2-m3` denendi, varsayılan kapalı
- [x] Kurum/öğrenci verisi izolasyonu (filtre ile yetki; sorgu sızıntısı testi) — zorunlu `institution_id`; öğrenci belgesi indekslenmez; `POST /rag/search` yalnız komisyon
- [x] Embedding önbelleği (içerik hash'i) — Redis `intibak:emb:{model}:{revision}:{sha256}`
- [x] Toplu indeksleme işi; model değişince yeniden indeksleme planı — `python -m intibak_api.rag.cli`; `docs/rag/reindex.md`
- [x] Geri çağırma (recall@k) ölçümü – altın set üzerinde — `docs/urun/rag-recall-olcumu.md`
## Bitti Tanımı
- [x] recall@k hedefi tanımlı ve karşılandı; izolasyon testi geçti — sentetik sette recall@5=1.000 ≥ 0.80; gerçek set gelince yeniden ölçülür
