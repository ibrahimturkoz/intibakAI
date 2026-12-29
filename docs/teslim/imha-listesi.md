# İçerik kullanım izni – imha listesi

Dayanak: md. 42, içerik kullanım izni proje bitimine kadar geçerlidir. İzin taslağı: `docs/hukuk/telif-kullanim-izinleri.md`.

Proje bitiş tarihi henüz belirlenmedi. Tarih netleşince aşağıdaki liste uygulanır ve tutanağa işlenir.

## Mevcut durum

İzinli BARÜ ders bilgi paketi, anonim geçmiş başvuru veya gerçek öğrenci belgesi alınmadı. Aşağıdaki kalemler şu an yalnızca sentetik veri içerir ya da boştur.

## İmha edilecek paket ve kopyalar

| # | Paket / kopya | Konum | Mevcut içerik | İmha yöntemi |
|---|---|---|---|---|
| 1 | Demo veritabanı ve rapor kopyaları (Compose) | `intibakai-demo_demo_data` birimi | Sentetik | `docker compose -f docker-compose.demo.yml down -v` |
| 2 | Demo veritabanı ve rapor kopyaları (yerel) | `apps/api/data/demo/` | Sentetik | Klasörü sil |
| 3 | Demo yedekleri | `demo-yedek/` | Sentetik veya yok | Klasörü sil |
| 4 | Geliştirme veritabanı ve yüklemeler | `apps/api/data/`, `apps/api/uploads/` | Sentetik | Klasörleri sil |
| 5 | Geliştirme Compose birimleri | `postgres_data`, `minio_data`, `qdrant_data`, `redis_data`, `clamav_data` | Sentetik veya yok | `docker compose down -v` |
| 6 | İndirilen PDF/Excel raporları | Kullanıcı bilgisayarı | Sentetik | Dosyaları sil |
| 7 | Demo logları | Docker json-file logları | Maskeli demo logu | Konteynerleri kaldır |
| 8 | BARÜ ders bilgi paketi ve kopyaları | Teslim alındığında kaydedilecek | Alınmadı | Kaynak kopya + RAG indeksi + embedding önbelleği silinir |
| 9 | Anonim geçmiş başvuru paketi | Yalnızca BARÜ ortamı | Alınmadı | BARÜ ortamında, kurum prosedürüyle |
| 10 | Gerçek golden set | Yalnızca BARÜ ortamı | Alınmadı | BARÜ ortamında, kurum prosedürüyle |

## Kapsam dışı

- Kamuya açık mevzuat atıfları (`docs/mevzuat/intibak-kurallari.yaml`) ve sentetik test setleri teslim paketinde kalır.
- Resmî öğrenci dosyası YÖD-0006'da kalır (md. 34); bu liste onu kapsamaz.

## Tutanak

Tarih: ________  Uygulayan: ________  Kontrol eden: ________
