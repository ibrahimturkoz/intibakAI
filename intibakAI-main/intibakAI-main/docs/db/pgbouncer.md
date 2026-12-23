# PgBouncer ve bağlantı havuzu

API, PostgreSQL'e doğrudan değil PgBouncer üzerinden bağlanır.

- Compose servisi: `pgbouncer` (`edoburu/pgbouncer:v1.26.2-p0`)
- `POOL_MODE=transaction`
- SQLAlchemy: `pool_pre_ping`, `pool_size`, `max_overflow`, `pool_recycle`
- psycopg `prepare_threshold=None` (transaction pooling ile named prepare kullanılmaz)

Yerel geliştirmede host portu `6432`. Ayrıntı: `docker-compose.yml`.
