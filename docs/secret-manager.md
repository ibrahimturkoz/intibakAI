# Secret Manager Planı

Sırlar `.env` dosyasında veya git geçmişinde tutulmaz. `.env.example` yalnızca yerel yer tutucu içerir.

## Kaynak

- Geliştirme: geliştirici makinesinde yerel `.env` (gitignore).
- Staging / prod: kurum secret manager (HashiCorp Vault, Azure Key Vault veya eşdeğeri). Seçim barındırma kararına bağlıdır. Md. 44 teyidi gelmeden ürün sabitlenmez.

## Enjekte edilen değerler

`DATABASE_URL`, `POSTGRES_PASSWORD`, `FIELD_ENCRYPTION_KEY`, `MINIO_ROOT_PASSWORD`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `REDIS_PASSWORD`, `QDRANT_API_KEY`, `REPORT_SIGNING_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `SENTRY_DSN`, SSO istemci sırları.

## Kurallar

- CI yalnızca GitHub Actions secrets kullanır; loglara yazılmaz.
- Pre-commit gitleaks tarar.
- Prod sırrı staging veya dev ortamına kopyalanmaz.
- Döndürme: sızıntıda derhal iptal + yeni sürüm; aksi halde 90 günde bir gözden geçirme (süre BT yazınca güncellenir).
- Sızıntı: ilgili sırrı secret manager'da iptal et, oturumları düşür, audit kaydı aç, olay planını işlet.
