# Kapasite notu (pilot)

Pilot tavanı **50 başvuru** / 1 fakültedir. Bu not kampüs kapasite planı değildir.

- Eşzamanlı kullanıcı hedefi: 10
- Tek BARÜ ortamı pilot için yeterlidir
- Worker: mevcut tek süreç (`WORKER_MAX_JOBS=2`) korunur
- DB havuzu ve PgBouncer ayarları büyütülmez
- Kampüs kapasite planı ayrı belgedir ve Bilgi İşlem teyidi ister

Yatay worker, CDN, WAF önü, okuma replikası ve dönem başı 2–3× yük testi Faz 12 kurumsal yayın kapısındadır. Kampüs ölçeği ölçülmeden “yüksek trafik hazır” yazılmaz.
