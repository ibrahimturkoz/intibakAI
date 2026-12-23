# Satır düzeyi yetki (Faz 02)

PostgreSQL RLS yerine sahiplik kontrolü **servis katmanında** yapılır. Her kaynak okuma/yazma işlemi `assert_application_access` / `assert_owner` çağırır.

## Kurallar

- Öğrenci yalnızca `users.auth_subject` kendi `Principal.subject` değerine eşit kayıtlara erişir.
- `commission_chair`, `commission_member` ve `admin` başvuru kayıtlarını inceleyebilir.
- `deleted_at` dolu kayıtlar öğrenciye kapalıdır.
- IDOR: istemciden gelen kaynak kimliği tek başına yeterli değildir; sahip satırı yüklenip doğrulanır.

Uygulama: `apps/api/intibak_api/authz/ownership.py`.
