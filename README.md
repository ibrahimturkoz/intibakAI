<div align="center">

# 🎓 İntibakAI

Canlı Link = https://intibakai-demo.vercel.app/

**Ders Denklik ve İntibak Karar Destek Sistemi**

Bartın Üniversitesi (BARÜ) için geliştirilen; transkript ve ders içeriklerini güvenli biçimde analiz eden, RAG ve çoklu ajan (multi-agent) mimarisiyle **kaynak gösteren öneriler** sunan, nihai kararı her zaman **akademik komisyona** bırakan modern karar destek platformu.

[![Next.js](https://img.shields.io/badge/Next.js-15-000000?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)](https://react.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-0F172A?logo=tailwindcss&logoColor=38BDF8)](https://tailwindcss.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Python_3.12-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Database-336791?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Qdrant](https://img.shields.io/badge/Qdrant-Vector_DB-DC244C)](https://qdrant.tech/)
[![Redis](https://img.shields.io/badge/Redis-Queue_%26_Cache-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C)](https://www.langchain.com/langgraph)

[Hızlı Başlangıç](#-hızlı-başlangıç) • [Mimari](#-mimari) • [Özellikler](#-öne-çıkan-özellikler) • [Güvenlik ve KVKK](#-güvenlik-ve-kvkk) • [Yol Haritası](#-geliştirme-yol-haritası) • [Dokümantasyon](#-dokümantasyon)

</div>

---

## 📌 Proje Özeti

**İntibakAI**, muafiyet, DGS ve yatay geçiş başvurularındaki ders eşleştirme ve intibak değerlendirme süreçlerini hızlandırmak ve standartlaştırmak amacıyla tasarlanmıştır.

> **Temel İlke — İnsan Döngüde (Human-in-the-Loop):**
> Yapay zekâ **nihai karar vermez.** Her eşleştirme önerisi belge ve sayfa kaynağıyla birlikte akademik komisyon üyesinin onayına sunulur; belirsiz ve istisnai durumlar doğrudan komisyona bırakılır.

### Öne Çıkan Özellikler

- **Güvenli Belge İşleme & OCR:** PDF/PNG/JPG yüklemelerinde uzantıya güvenmeden magic-byte doğrulaması, boyut/sayfa limiti, UUID yeniden adlandırma ve izole işleme yaklaşımı.
- **RAG & Vektör Arama:** Müfredat, ders içerikleri ve mevzuat metinlerinin Qdrant üzerinde indekslenerek kaynaklı getirim (retrieval) yapılması.
- **Çoklu Ajan Öneri Motoru:** LangGraph tabanlı akışla sentetik ve gerçek pilot senaryolarda muafiyet, DGS ve yatay geçiş için yapılandırılmış (structured output) öneri üretimi.
- **Komisyon Karar Ekranı:** Dersleri yan yana karşılaştırma, dayanak belge/sayfa görüntüleme, istisna ve birleştirme gerekçesi ekleme.
- **Raporlama ve Denetim İzi:** Başvuru çıktıları, ölçüm metrikleri ve kim/ne zaman/hangi kaydı gördü veya değiştirdi bilgisini tutan audit log yapısı.
- **Erişilebilirlik & Kalite Kapıları:** Otomatik birim testleri, kapsam (coverage) takibi, `axe` erişilebilirlik testleri ve E2E doğrulamaları.

---

## 🏗 Mimari

```mermaid
flowchart LR
    U[Öğrenci / Komisyon Üyesi] --> W[Next.js 15 Web<br/>React 19 · Tailwind v4]
    W --> A[FastAPI Backend<br/>Python 3.12]
    A --> PG[(PostgreSQL<br/>Veri & Audit Log)]
    A --> R[(Redis<br/>Önbellek & Kuyruk)]
    A --> Q[(Qdrant<br/>Vektör Arama)]
    A --> LG[LangGraph<br/>Çoklu Ajan Öneri Motoru]
    LG --> Q
```

### Teknoloji Yığını

| Katman | Teknoloji |
| :--- | :--- |
| **Frontend** | Next.js 15 (App Router), React 19, Tailwind CSS v4, TypeScript |
| **Backend** | FastAPI (Python 3.12), `uv` workspace |
| **Veritabanı & Kuyruk** | PostgreSQL, Redis |
| **Vektör DB & AI Orkestrasyon** | Qdrant, LangGraph |
| **Paket & Altyapı** | `pnpm` monorepo, Docker Compose (dev / staging / prod / demo) |
| **Kalite & Format** | Prettier, Ruff, Pytest, TypeScript typecheck, Axe, E2E |

---

## 🚀 Hızlı Başlangıç

### Gereksinimler

- **Node.js** (LTS) ve **`pnpm`** (`packageManager: pnpm@12.30.1`)
- **Python 3.12+** ve **[`uv`](https://docs.astral.sh/uv/)**
- **Docker & Docker Compose** (opsiyonel; konteynerli demo ve servisler için)

### 1) Sentetik Demo (Yerel)

Bağımlılıklar kurulduktan sonra sentetik demo ortamını tek komutla başlatabilirsiniz:

```bash
pnpm install
pnpm demo
```

Uygulama varsayılan olarak **`http://localhost:3000`** adresinde açılır.

Demo verisini sıfırlamak için:

```bash
pnpm demo:reset
```

API demo duman testi (smoke test) için:

```bash
pnpm demo:smoke
```

### 2) Docker ile Demo

```bash
pnpm demo:docker
# veya doğrudan:
docker compose -f docker-compose.demo.yml up --build
```

### 3) Geliştirme Sunucusu

```bash
pnpm dev
```

Sunum akışı için [`docs/demo/sunum-akisi.md`](docs/demo/sunum-akisi.md), teslim paketi için [`docs/teslim/README.md`](docs/teslim/README.md) dosyalarına göz atabilirsiniz.

---

## 📁 Proje Yapısı

```text
intibakAI/
├── apps/
│   ├── web/                     # Next.js 15 (App Router) arayüz uygulaması
│   └── api/                     # FastAPI (Python 3.12) servis uygulaması
├── deploy/                      # Dağıtım yapılandırmaları
├── docs/
│   ├── demo/                    # Sunum ve demo akışı dokümanları
│   ├── teslim/                  # Akademik teslim paketi
│   ├── todo/                    # Fazlara bölünmüş geliştirme yol haritası (00–12)
│   └── urun/                    # Ürün ve görüşme notları
├── scripts/                     # Demo ve yardımcı otomasyon betikleri
├── .agents/                     # Geliştirme kuralları, iş akışları ve beceriler
├── AGENTS.md                    # Proje geneli çalışma kuralları
├── docker-compose*.yml          # Geliştirme, demo, staging ve prod ortamları
├── package.json                 # Monorepo script'leri ve pnpm ayarları
└── pyproject.toml               # Python (uv) workspace yapılandırması
```

---

## 🛠 Komutlar

### Web & Monorepo (`pnpm`)

| Komut | Açıklama |
| :--- | :--- |
| `pnpm dev` | Web geliştirme sunucusunu başlatır |
| `pnpm demo` | Sentetik demoyu `http://localhost:3000` adresinde açar |
| `pnpm demo:reset` | Sentetik demo verisini sıfırlar |
| `pnpm demo:docker` | Docker Compose ile demoyu ayağa kaldırır |
| `pnpm demo:smoke` | Backend demo duman testini çalıştırır |
| `pnpm build` | Web uygulamasını production modunda derler |
| `pnpm lint` | ESLint ve Prettier kontrolünü çalıştırır |
| `pnpm format` | Prettier ile kod ve dokümanları biçimlendirir |
| `pnpm typecheck` | TypeScript tip kontrolünü çalıştırır |
| `pnpm test` | Web birim testlerini çalıştırır |
| `pnpm test:coverage` | Test kapsam (coverage) raporunu üretir |
| `pnpm test:axe` | Erişilebilirlik (axe) testlerini çalıştırır |
| `pnpm test:e2e` | Uçtan uca (E2E) testleri çalıştırır |

### API (`uv` / Python)

```bash
uv run --directory apps/api pytest
uv run --directory apps/api ruff check
```

---

## 🔐 Güvenlik ve KVKK

İntibakAI, **OWASP ASVS** ve **KVKK** prensipleri temel alınarak tasarlanmıştır:

- **Kimlik & Yetkilendirme:** Kurumsal SSO (OIDC) öncelikli yaklaşım, Argon2id parola özetleme, `HttpOnly` + `Secure` + `SameSite=Lax` çerezler, akademisyen/yönetici için MFA zorunluluğu ve her endpoint'te sunucu tarafı RBAC + kaynak sahipliği kontrolü.
- **Girdi/Çıktı Güvenliği:** Pydantic/Zod şema doğrulaması, parametrik sorgular/ORM, `dangerouslySetInnerHTML` yasağı, sıkı CORS ve güvenlik başlıkları (CSP, HSTS, X-Content-Type-Options, Referrer-Policy).
- **Dosya Yükleme Güvenliği:** Yalnızca PDF/PNG/JPG, magic-byte kontrolü, boyut/sayfa limiti, UUID dosya adı, özel depolama ve izole işleme.
- **Yapay Zekâ Güvenliği:** Belge içerikleri güvenilmez veri olarak işlenir (prompt injection savunması). LLM çıktıları şema doğrulamasından geçer; üçüncü taraf sağlayıcılara gönderilecek veride kişisel bilgiler maskelenir.
- **Veri Gizliliği & Denetim:** Kişisel alanların uygulama düzeyinde şifrelenmesi, TLS 1.2+, aydınlatma metni/açık rıza akışı ve kişisel veri içermeyen audit log kayıtları.

Detaylı güvenlik kuralları için [`.agents/rules/security.md`](.agents/rules/security.md) dosyasına bakın.

---

## 🗺 Geliştirme Yol Haritası

Proje 12 haftalık fazlara bölünmüştür. Her faz için ayrı kontrol listesi [`docs/todo/00-INDEX.md`](docs/todo/00-INDEX.md) altında takip edilir:

| Faz | Kapsam | Durum / Öncelik |
| :---: | :--- | :--- |
| **00** | Hukuk, KVKK, kararlar ve veri seti hazırlığı | 🔴 Kritik |
| **01** | Repo, CI/CD ve ortam kurulumları | 🔴 Kritik |
| **02** | Veritabanı şeması, migration ve yedekleme | 🔴 Kritik |
| **03** | Kimlik doğrulama, RBAC ve MFA | 🔴 Kritik |
| **04** | Belge yükleme, güvenli işleme ve OCR | 🔴 Kritik |
| **05** | Embedding ve Qdrant RAG altyapısı | 🟠 Yüksek |
| **06** | Multi-agent öneri motoru (sentetik; muafiyet + DGS + yatay geçiş) | 🟠 Yüksek |
| **07** | Öğrenci ve komisyon arayüzleri (UX) | 🟠 Yüksek |
| **08** | Raporlama ve ölçüm çıktıları | 🟠 Yüksek |
| **09** | Güvenlik sertleştirme (gerçek veri öncesi kapı) | 🔴 Kritik |
| **10** | Pilot yük testi ve performans optimizasyonu | 🔴 Kritik |
| **11** | Sentetik/gerçek değerlendirme (eval) seti ve kalite testleri | 🔴 Kritik |
| **12** | Akademik teslim ve kurumsal yayın hazırlığı | 🔴 Kritik |

---

## 📚 Dokümantasyon

- [`AGENTS.md`](AGENTS.md) — Proje genelinde geçerli kısa agent ve geliştirme kuralları
- [`.agents/rules/security.md`](.agents/rules/security.md) — Güvenlik ve KVKK standartları
- [`docs/todo/00-INDEX.md`](docs/todo/00-INDEX.md) — Faz bazlı TODO ana dizini
- [`docs/demo/sunum-akisi.md`](docs/demo/sunum-akisi.md) — Demo ve sunum senaryosu
- [`docs/teslim/README.md`](docs/teslim/README.md) — Teslim paketi özeti
- [`CHANGELOG.md`](CHANGELOG.md) — Sürüm notları

---

## 📄 Lisans ve Sahiplik

Kaynak kod kapalıdır ve aksi yazılı olarak belirtilmediği sürece üniversiteye ait teslim olarak değerlendirilir.
