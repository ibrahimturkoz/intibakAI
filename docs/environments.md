# Ortamlar

| Ortam   | Compose                                             | `APP_ENV`   | Veri                    |
| ------- | --------------------------------------------------- | ----------- | ----------------------- |
| dev     | `docker-compose.yml` + `docker-compose.dev.yml`     | development | sentetik / yerel        |
| staging | `docker-compose.yml` + `docker-compose.staging.yml` | staging     | anonim veya sentetik    |
| prod    | `docker-compose.yml` + `docker-compose.prod.yml`    | production  | gerçek veri, ayrı hesap |

## Yasak

Prod veritabanı, nesne deposu veya yedek **asla** dev veya staging'e kopyalanmaz. İhtiyaç halinde yalnızca anonimleştirilmiş örnek kullanılır.

## Çalıştırma

```bash
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```
