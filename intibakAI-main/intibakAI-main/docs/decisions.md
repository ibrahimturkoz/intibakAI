# Mimari Kararlar (ADR özeti) – agent bunu okur, rapordan tekrar çıkarım yapmaz

| # | Karar | Durum |
|---|---|---|
| 1 | Monorepo: `apps/web` (Next.js), `apps/api` (FastAPI), `packages/shared` | Öneri |
| 2 | ORM: **SQLAlchemy 2 + Alembic** (API Python; Prisma Python'da resmi değil) | Karar |
| 3 | Ajan orkestrasyonu: **sadece LangGraph** (CrewAI ile ikisi birden kullanılmaz) | Öneri |
| 4 | LLM: model adı **config** (`LLM_MODEL`). Adaylar (2026-12 doğrulama): `claude-sonnet-5-6`, `claude-haiku-5-5`, `gpt-5.6-terra`. Koda gömülmez. Sağlayıcı/bölge: `docs/hukuk/yurtdisi-ai-veri-aktarimi.md` | Karar (kimlik); sağlayıcı hukuk onayı bekliyor |
| 5 | Kuyruk: Redis + Arq (veya Celery) | Öneri |
| 6 | Depolama: S3 uyumlu özel bucket | Öneri |
| 7 | Kimlik: önce BARÜ SSO (OIDC/SAML); yoksa e-posta+MFA | Öneri; BT birimi onayı bekliyor |
| 8 | Barındırma: birincil Türkiye; yoksa AB bölgesi. Global LLM dağıtımı kapalı. Veri konumu belgelenir | Karar (bölge ilkesi); sağlayıcı seçimi bekliyor |

## Rapordaki Düzeltilmesi Gereken İddialar
- "%99.2 OCR doğruluğu", "%100 doğrulanabilir", "<3 dk", "%95 daha hızlı" → **ölçülmeden yazma**. Pilot veriyle ölç, sonra yaz.
- "İş yükü sıfıra yakın" → karar destek sistemi olduğu için gerçekçi değil; "ön inceleme yükü azalır" de.
- AKTS "%20 sınırı" ve diğer mevzuat kuralları **yazılı mevzuattan** alınıp sürümlenmeli (hardcode yok). BARÜ yönergesi muaf AKTS tavanı **%50**; içerik uyumu **%75**. Kaynak: `docs/mevzuat/intibak-kurallari.yaml`.
