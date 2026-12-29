# Gerçek veri kapısı (Faz 09)

Durum: teknik kapı kapalı. Gerçek veya anonim pilot verisi takım kişisel bilgisayarına ve geliştirme ortamına inmez.

## Kurallar
- Geliştirme ve staging yalnız sentetik veri kullanır (`REAL_PILOT_DATA=false`).
- `REAL_PILOT_DATA=true` yalnız `APP_ENV=production` ve BARÜ sunucusunda kabul edilir.
- Prod veritabanı, nesne deposu veya yedek dev/staging'e kopyalanmaz (md. 48 formda boş; mevcut yasak durur).
- Md. 23 teyit edilene kadar takım ham arşiv açmaz. Anonim paket, BARÜ anonimleştirmesi teyidinden sonra gelir.
- Md. 25: gerçek veri yalnız BARÜ sunucusunda işlenir. Md. 44 BT kapasite teyidi bekler; topoloji sabitlenmez.

## Takım gerçek kimlikli belge (md. 24) — prosedür, erişim yok
Yazılı gizlilik taahhüdü, sınırlı süre, erişim kaydı ve iş bitince yetki kalkması zorunludur. Md. 23 soru işaretli olduğu için bu yol **açılmaz**. Taslak taahhüt: `docs/guvenlik/gizlilik-taahhudu.md`.
