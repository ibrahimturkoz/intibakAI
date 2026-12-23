# Altın veri seti (golden set)

Durum: şema ve kabul ölçütleri hazır. Gerçek komisyon kararları **Onay bekliyor** (BARÜ arşiv + anonimleştirme izni).

## Amaç
AI önerisini, komisyonun verdiği gerçek kararlarla karşılaştırmak. Set, model ayarı veya kural ezberi için kullanılmaz.

## Kayıt şeması (JSON)
```json
{
  "case_id": "anon-0001",
  "rule_version": "1.0.0",
  "application_type": "muafiyet|dgs|yatay_gecis|kurum_ici",
  "target_program": "anon-program",
  "source_courses": [
    {"code": "X", "name": "...", "ects": 5, "grade": "BB", "year": 2023, "content_ref": "doc-1"}
  ],
  "requested_maps": [{"source": ["X"], "target": "BARU101"}],
  "gold_decision": [
    {"target": "BARU101", "result": "muaf|ret|kismi", "grade_written": "BB", "reason_code": "R-EVAL-05"}
  ],
  "docs": {"transcript": "anon-t-0001.pdf", "contents": ["anon-c-0001.pdf"]}
}
```

## Kabul
- En az 50 başvuru; hedef 100.
- Her kayıtta en az bir komisyon/YK sonucu.
- Kimlik alanları yok; `case_id` geri eşlenemez (geliştirici kopyasında).
- Karar, yürürlükteki yönerge dönemine göre etiketlenir.

## Sentetik örnek
`golden-set-sentetik.json`: 6 uydurma kayıt (`synth-*`), yalnızca test/geliştirme için. Doğruluk metriğine katılmaz.

## Dosya yerleşimi (veri gelince)
`data/golden/` gitignore; örnek şema bu belgede kalır. Gerçek PDF commit edilmez.

Onay: ________  Tarih: ________  Kayıt sayısı: ________
