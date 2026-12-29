# Ortamlar

| Ortam   | Compose                                             | `APP_ENV`   | Veri                                          |
| ------- | --------------------------------------------------- | ----------- | --------------------------------------------- |
| dev     | `docker-compose.yml` + `docker-compose.dev.yml`     | development | sentetik / yerel                              |
| staging | `docker-compose.yml` + `docker-compose.staging.yml` | staging     | sentetik                                      |
| prod    | `docker-compose.yml` + `docker-compose.prod.yml`    | production  | gerçek veri, ayrı hesap; yalnız BARÜ sunucusu |

## Yasak

Prod veritabanı, nesne deposu veya yedek **asla** dev veya staging'e kopyalanmaz. Gerçek veya anonim pilot verisi takım kişisel bilgisayarına inmez. `REAL_PILOT_DATA=true` geliştirmede reddedilir.

Anonim paket, md. 23 BARÜ teyidinden sonra ve yalnız BARÜ ortamında açılır.

## Çalıştırma

```bash
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```
