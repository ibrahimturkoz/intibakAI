# Yedekleme ve geri yükleme

Yedek, geri yükleme denenmeden geçerli sayılmaz.

## Otomatik yedek

```bash
# DATABASE_URL libpq biçiminde olmalı (postgresql://...)
python -m intibak_api.ops.cli backup --out ./data/backups
```

Üretimde günlük `pg_dump --format=custom` alınır; dosyalar özel depoda, uygulama sunucusundan ayrı tutulur.

## Geri yükleme tatbikatı

Ayrı, boş bir doğrulama veritabanına yükle:

```bash
python -m intibak_api.ops.cli restore-test --dump ./data/backups/intibak-YYYYMMDD.dump
```

Kontrol: tablo sayısı, örnek başvuru satırı, `audit_logs` satır sayısı yedekle aynı olmalı.

## Önkoşul

`pg_dump` / `pg_restore` ve ayakta bir PostgreSQL gerekir. Docker veya yerel sunucu yoksa tatbikat çalıştırılmaz.
