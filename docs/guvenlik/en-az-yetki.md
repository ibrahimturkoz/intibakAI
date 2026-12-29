# En az yetki

| Hesap | Yetki |
|---|---|
| Postgres uygulama kullanıcısı | süper kullanıcı değil (`deploy/postgres/01-harden.sh`) |
| `intibak_migrator` | yalnız şema göçü |
| `intibak_readonly` | okuma |
| MinIO | kök kullanıcı değil, servis hesabı (`S3_ACCESS_KEY`) |
| Redis / Qdrant | staging/prod özel ağ; parola/API anahtarı secret manager |
| Worker | uid 10001, salt okunur, yetenek yok, iç ağ |
| API konteyner | uid 10001 |

Bucket: özel, public policy silinir, SSE-S3.
