# Secret Manager Planı

Sırlar `.env` dosyasında veya git geçmişinde tutulmaz. `.env.example` yalnızca yerel yer tutucu içerir.

## Kaynak

- Geliştirme: geliştirici makinesinde yerel `.env` (gitignore).
- Staging / prod: kurum secret manager (HashiCorp Vault, Azure Key Vault veya eşdeğeri). Seçim barındırma kararına bağlıdır.

## Enjekte edilen değerler

`DATABASE_URL`, `POSTGRES_PASSWORD`, `FIELD_ENCRYPTION_KEY`, `MINIO_ROOT_PASSWORD`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `SENTRY_DSN`, SSO istemci sırları.

## Kurallar

- CI yalnızca GitHub Actions secrets kullanır; loglara yazılmaz.
- Pre-commit gitleaks tarar.
- Prod sırrı staging veya dev ortamına kopyalanmaz.
- Döndürme: sızıntıda derhal, aksi halde periyodik.
