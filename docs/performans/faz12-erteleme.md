# Faz 12’ye ertelenen ölçek maddeleri

Aşağıdakiler bu fazda kurulmaz; yalnız plan olarak durur.

| Madde | Neden ertelendi |
|---|---|
| Yatay worker ölçekleme | Pilot tek worker ile 50 başvuru yeter |
| CDN | Akademik demo / tek origin |
| WAF önü | Faz 09: pilot için ters vekil + rate limit |
| Okuma replikası | Kampüs okuma yükü yok |
| PgBouncer yeniden ayarı | Mevcut `DEFAULT_POOL_SIZE=20` korunur |
| Dönem başı öncelik kuyruğu | Canlı yayın maddesi |
| Dönem başı 2–3× yük testi | Pilot ölçümünden sonra |
