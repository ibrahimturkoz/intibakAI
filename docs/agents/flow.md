# Multi-agent öneri akışı (Faz 06)

AI yalnızca öneri üretir. Her koşunun çıktısı `öneri` + `komisyon kararı bekleniyor` olur; `final_decision` her zaman `null`.

```mermaid
stateDiagram-v2
    [*] --> Parser
    Parser --> Matcher: şema geçerli
    Parser --> [*]: lisansüstü / kapsam dışı
    Matcher --> Policy: kaynaklı üç sinyal
    Matcher --> Matcher: şema geçersiz, max 3 deneme
    Policy --> Summary: YAML 1.0.1 eşikleri
    Summary --> [*]: öneri, komisyon bekleniyor
```

Düğümler:
1. **Parser** — başvuru türü, ders satırları; belge metni veri bloğudur.
2. **Matcher** — haftalık konu, kazanım, konu+AKTS/saat. Ad birebir gerekmez. Kaynaksız iddia reddedilir. Eksik sinyal veya birleşik skor 0.70–0.80 → belirsiz.
3. **Policy** — eşikler `docs/mevzuat/intibak-kurallari.yaml`. %50 tavan aşımı işaretlenir. md. 5/8 ve eksik Türkçe içerik komisyona bırakılır; başvuru durmaz.
4. **Özet** — gerekçe + kaynak + ham/dönüşmüş not. Nihai karar yazılmaz.

RAG: öğrenci yüklemesi indekslenmez. Kapalı fakülte paketi, izin netleşmeden alınmaz.
