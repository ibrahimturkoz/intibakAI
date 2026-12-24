# Faz 02 – Veritabanı
- [x] Şema: users, roles, institutions, programs, courses, syllabi, applications, documents, extractions, matches, decisions, reports, audit_logs, regulation_rules (sürümlü)
- [x] UUID birincil anahtar; `created_at/updated_at`; yumuşak silme + KVKK gerçek silme akışı
- [x] Alembic migration'ları (geri alınabilir)
- [x] İndeksler (başvuru durumu, kullanıcı, tarih); `EXPLAIN` ile doğrula (PostgreSQL 16: üç sorgu da Bitmap Index Scan)
- [x] Kişisel alanlar için uygulama düzeyi şifreleme (TC, öğrenci no)
- [x] Row-level yetki kontrolü stratejisi (sahiplik kontrolü servis katmanında)
- [x] Audit log tablosu (değiştirilemez, ekle-sadece)
- [x] PgBouncer/bağlantı havuzu ayarı
- [x] Otomatik yedek + **geri yükleme testi** (yedek alınıp denenmeyen yedek değildir) (`docs/db/backup-restore.md` tatbikat kaydı)
- [x] Tohum verisi (seed) sadece sahte veri içerir
## Bitti Tanımı
- [x] Migration sıfırdan çalışır; geri yükleme tatbikatı yapıldı (PostgreSQL 16.16, 2026-12-24)
