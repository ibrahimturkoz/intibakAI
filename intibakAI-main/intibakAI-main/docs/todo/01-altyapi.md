# Faz 01 – Altyapı & Geliştirici Ortamı
- [ ] Monorepo kur (pnpm workspaces + `uv` Python), `.gitignore`, `.editorconfig`
- [ ] `apps/web`: Next.js 15, TS strict, Tailwind v4, Shadcn
- [ ] `apps/api`: FastAPI, Pydantic v2, yapılandırma (`pydantic-settings`), sağlık uç noktası
- [ ] Docker Compose: postgres, redis, qdrant, minio, clamav
- [ ] `.env.example` (gerçek sır yok); sırlar için secret manager planı
- [ ] Lint/format: ESLint, Prettier, Ruff, mypy/pyright; pre-commit (gitleaks dahil)
- [ ] CI (GitHub Actions): lint, typecheck, test, `pnpm audit`, `pip-audit`, SAST (CodeQL/Semgrep), konteyner taraması (Trivy)
- [ ] Dependabot/Renovate
- [ ] Ortamlar: dev / staging / prod ayrı; prod verisi asla dev'e kopyalanmaz
- [ ] Yapılandırılmış log (JSON, korelasyon ID, kişisel veri maskeli)
- [ ] Hata izleme (Sentry vb.) + temel metrik (Prometheus/OpenTelemetry)
## Bitti Tanımı
- [ ] `docker compose up` ile tüm yığın çalışır; CI yeşil
