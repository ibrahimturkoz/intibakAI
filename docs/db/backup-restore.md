# Yedekleme ve geri yükleme

Yedek, geri yükleme denenmeden geçerli sayılmaz.

## Otomatik yedek

```bash
# DATABASE_URL libpq biçiminde olmalı (postgresql://...)
python -m intibak_api.ops.cli backup --out ./data/backups
```

Üretimde günlük `pg_dump --format=custom` alınır; dosyalar özel depoda, uygulama sunucusundan ayrı tutulur.

## Geri yükleme tatbikatı

Ayrı, boş bir doğrulama veritabanına yükle (`--target-url` veya `RESTORE_DATABASE_URL`; `DATABASE_URL` ile aynı veritabanı reddedilir):

```bash
python -m intibak_api.ops.cli restore-test \
  --dump ./data/backups/intibak-YYYYMMDDTHHMMSSZ.dump \
  --target-url postgresql+psycopg://USER:PASS@HOST:5432/intibak_restore
```

Komut, kaynak ve geri yüklenen veritabanındaki tüm tabloların satır sayılarını karşılaştırır; fark varsa hata verir, yoksa `restore_ok=1` yazar.

## Tatbikat kaydı

| Tarih | Ortam | Sonuç |
|---|---|---|
| 2026-12-24 | Yerel PostgreSQL 16.16 | `alembic upgrade head` → `downgrade base` → `upgrade head` başarılı; `alembic check` fark yok; seed → `backup` → `restore-test` tüm tablolarda satır sayıları eşit |

## Önkoşul

`pg_dump` / `pg_restore` ve ayakta bir PostgreSQL gerekir. Docker veya yerel sunucu yoksa tatbikat çalıştırılmaz.
