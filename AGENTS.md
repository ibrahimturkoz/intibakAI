# İntibakAI – Agent Kuralları (kısa tut)

Proje: Ders denklik/intibak karar destek sistemi (BARÜ). Dil: arayüz Türkçe, kod/commit İngilizce.
Yığın: Next.js 15 (App Router) + React 19 + Tailwind v4 | FastAPI (Python 3.12) | PostgreSQL | Qdrant | Redis | LangGraph.

## Altın Kurallar
1. **Önce plan, sonra kod.** 3+ dosyalık işte kısa plan sun, onay bekle.
2. **Tek görev = tek commit.** Küçük, geri alınabilir değişiklikler.
3. **Güvenlik pazarlık konusu değildir** → `.agents/rules/security.md`.
4. **AI nihai karar vermez.** Her çıktı akademisyen onayına gider (insan-döngüde).
5. Sır/anahtar/kişisel veri koda, loga, commit'e **asla** girmez.
6. Emin değilsen **sor**, varsayma. Uydurma API/paket kullanma; sürümü doğrula.
7. Her özellik: test + hata durumu + yükleniyor/boş durum + erişilebilirlik.

## Token Disiplini
- Sadece görevle ilgili dosyaları oku. Tüm repoyu tarama.
- Dosya içeriğini sohbette tekrar yazma; değişikliği diff olarak ver.
- Cevaplar kısa: gerekçe max 5 madde.
- Uzun işleri `docs/todo/` fazlarına böl; her oturum tek faz.

## Komutlar
- `pnpm dev|build|lint|typecheck|test` (web) · `uv run pytest` / `ruff check` (api)
- Bitirmeden önce: lint + typecheck + test yeşil olmalı.

## Detay için (gerektiğinde oku)
`.agents/rules/` · `docs/todo/00-INDEX.md` · `docs/decisions.md`
