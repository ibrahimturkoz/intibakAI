# Faz 01 – Altyapı & Geliştirici Ortamı
- [x] Monorepo kur (pnpm workspaces + `uv` Python), `.gitignore`, `.editorconfig`
- [x] `apps/web`: Next.js 15, TS strict, Tailwind v4, Shadcn
- [x] `apps/api`: FastAPI, Pydantic v2, yapılandırma (`pydantic-settings`), sağlık uç noktası
- [x] Docker Compose: postgres, redis, qdrant, minio, clamav
- [x] `.env.example` (gerçek sır yok); sırlar için secret manager planı
- [x] Lint/format: ESLint, Prettier, Ruff, mypy/pyright; pre-commit (gitleaks dahil)
- [x] CI (GitHub Actions): lint, typecheck, test, `pnpm audit`, `pip-audit`, SAST (CodeQL/Semgrep), konteyner taraması (Trivy)
- [x] Dependabot/Renovate
- [x] Ortamlar: dev / staging / prod ayrı; prod verisi asla dev'e kopyalanmaz
- [x] Yapılandırılmış log (JSON, korelasyon ID, kişisel veri maskeli)
- [ ] Hata izleme (Sentry vb.) + temel metrik (Prometheus/OpenTelemetry) (Bekliyor: Sentry DSN)
## Bitti Tanımı
- [ ] `docker compose up` ile tüm yığın çalışır; CI yeşil (Bekliyor: Docker kurulumu ve GitHub Actions çalıştırması)
