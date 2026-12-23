# Faz 02 – Veritabanı
- [ ] Şema: users, roles, institutions, programs, courses, syllabi, applications, documents, extractions, matches, decisions, reports, audit_logs, regulation_rules (sürümlü)
- [ ] UUID birincil anahtar; `created_at/updated_at`; yumuşak silme + KVKK gerçek silme akışı
- [ ] Alembic migration'ları (geri alınabilir)
- [ ] İndeksler (başvuru durumu, kullanıcı, tarih); `EXPLAIN` ile doğrula
- [ ] Kişisel alanlar için uygulama düzeyi şifreleme (TC, öğrenci no)
- [ ] Row-level yetki kontrolü stratejisi (sahiplik kontrolü servis katmanında)
- [ ] Audit log tablosu (değiştirilemez, ekle-sadece)
- [ ] PgBouncer/bağlantı havuzu ayarı
- [ ] Otomatik yedek + **geri yükleme testi** (yedek alınıp denenmeyen yedek değildir)
- [ ] Tohum verisi (seed) sadece sahte veri içerir
## Bitti Tanımı
- [ ] Migration sıfırdan çalışır; geri yükleme tatbikatı yapıldı
