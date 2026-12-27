# İlerleme Notu (max 30 satır; agent günceller)
- Faz 00: hukuk/pilot taslakları yazıldı; kural YAML, metrik, STRIDE, maliyet tamam; hukuki onay, SSO/barındırma, altın set bekliyor.
- Faz 00 teknik: 1A LLM provider+PII, 2A mock auth, 3B anonim arşiv iskeleti `apps/api` altında.
- Faz 01: monorepo, web/api iskeleti, Compose, CI, log/metrik kuruldu; Sentry DSN, Docker ve yeşil CI bekliyor.
- Faz 02: şema, Alembic, şifreleme, audit, seed ve havuz ayarı yazıldı; PostgreSQL EXPLAIN ve geri yükleme tatbikatı bekliyor.
- Faz 03: `AUTH_MODE=local` (Argon2id+HIBP, çerez oturum+refresh rotasyonu, personele TOTP, RBAC+yetki matrisi, rate limit, auth audit) yazıldı; SSO, SMTP, Turnstile anahtarı ve Redis limiter bekliyor.
- Faz 04: yükleme, ClamAV, OCR, çıkarım, SSE tamam; pilot alan doğruluğu gerçek veri bekliyor.
- Faz 05: yerel bge-m3, Qdrant hibrit arama, kurum izolasyonu, embedding önbelleği, toplu indeks/reindex; sentetik recall@5=1.000. Gerçek izlence seti bekliyor.
- Hoca formu işlendi: `docs/urun/hoca-gorusmesi.md`. Faz 06–12 buna göre yenilendi. Açık: lisansüstü (md. 5 çift işaret), md. 1/35–38/43–61 boş, veri sorumlusu hukuk teyidi.
- Faz 06: LangGraph öneri motoru (Parser→Matcher→Policy→Özet); YAML 1.0.1; muafiyet/DGS/yatay geçiş sentetik senaryoları `öneri` üretir, nihai karar yazılmaz. Dış model kapalı.
