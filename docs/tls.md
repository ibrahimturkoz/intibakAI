# TLS

- İstemci ↔ ters vekil: TLS 1.2 ve 1.3 (`deploy/nginx/default.conf`). Sertifika `certs/tls.crt` ve `certs/tls.key` (gitignore). Yerel deneme için kurum sertifikası yoksa öz-imzalı üret; üretimde BARÜ sertifikası kullanılır.
- HSTS: `max-age=63072000; includeSubDomains; preload`
- DB / Redis / Qdrant: host portu yok (`docker-compose.prod.yml`); yalnız özel ağ.
- Md. 44 boş: gerçek veri hedefi BARÜ sunucusu; BT kapasite teyidi gelmeden ağ topolojisi sabitlenmez.
- Prod DB bağlantısında `sslmode=require` BARÜ işletim notuna yazılır; compose iç ağı teyitten sonra sıkılaştırılır.
