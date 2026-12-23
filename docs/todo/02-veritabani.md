# Faz 02 – Veritabanı
- [x] Şema: users, roles, institutions, programs, courses, syllabi, applications, documents, extractions, matches, decisions, reports, audit_logs, regulation_rules (sürümlü)
- [x] UUID birincil anahtar; `created_at/updated_at`; yumuşak silme + KVKK gerçek silme akışı
- [x] Alembic migration'ları (geri alınabilir)
- [ ] İndeksler (başvuru durumu, kullanıcı, tarih); `EXPLAIN` ile doğrula (Bekliyor: PostgreSQL sunucusu yok)
- [x] Kişisel alanlar için uygulama düzeyi şifreleme (TC, öğrenci no)
- [x] Row-level yetki kontrolü stratejisi (sahiplik kontrolü servis katmanında)
- [x] Audit log tablosu (değiştirilemez, ekle-sadece)
- [x] PgBouncer/bağlantı havuzu ayarı
- [ ] Otomatik yedek + **geri yükleme testi** (yedek alınıp denenmeyen yedek değildir) (Bekliyor: PostgreSQL ve pg_dump/pg_restore yok)
- [x] Tohum verisi (seed) sadece sahte veri içerir
## Bitti Tanımı
- [ ] Migration sıfırdan çalışır; geri yükleme tatbikatı yapıldı (Bekliyor: PostgreSQL + geri yükleme tatbikatı)
