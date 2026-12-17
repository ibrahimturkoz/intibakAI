# Mimari Kararlar (ADR özeti) – agent bunu okur, rapordan tekrar çıkarım yapmaz

| # | Karar | Durum |
|---|---|---|
| 1 | Monorepo: `apps/web` (Next.js), `apps/api` (FastAPI), `packages/shared` | Öneri |
| 2 | ORM: **API Python olduğu için SQLAlchemy 2 + Alembic** (Prisma Python'da resmi değil; raporda Prisma yazıyor → düzelt) | Onay bekliyor |
| 3 | Ajan orkestrasyonu: **sadece LangGraph** (CrewAI ile ikisi birden kullanılmaz) | Öneri |
| 4 | LLM modelleri: raporda "Claude 3.5 Sonnet / GPT-4o" yazıyor; **güncel sürümleri doğrula**, model adını config'ten oku (koda gömme) | Açık |
| 5 | Kuyruk: Redis + Arq (veya Celery) | Öneri |
| 6 | Depolama: S3 uyumlu özel bucket | Öneri |
| 7 | Kimlik: BARÜ SSO (OIDC/SAML) mümkünse; değilse e-posta+MFA | BT birimiyle görüşülecek |
| 8 | Barındırma: Türkiye/AB bölgesi; KVKK için veri konumu belgelenir | Açık |

## Rapordaki Düzeltilmesi Gereken İddialar
- "%99.2 OCR doğruluğu", "%100 doğrulanabilir", "<3 dk", "%95 daha hızlı" → **ölçülmeden yazma**. Pilot veriyle ölç, sonra yaz.
- "İş yükü sıfıra yakın" → karar destek sistemi olduğu için gerçekçi değil; "ön inceleme yükü azalır" de.
- AKTS "%20 sınırı" ve diğer mevzuat kuralları **yazılı mevzuattan** alınıp sürümlenmeli (hardcode yok).
