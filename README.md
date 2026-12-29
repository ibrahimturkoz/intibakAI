# İntibakAI – Geliştirme Yol Haritası Paketi

Bu paket, **Google Antigravity** ile proje geliştirmeye başlamak için hazırdır.

## Kurulum (2 dk)
1. Klasörü proje köküne aç (`File > Open Folder`).
2. `AGENTS.md` ve `.agents/` klasörü otomatik okunur (Antigravity hem `AGENTS.md` hem `GEMINI.md` destekler; ikisi varsa `GEMINI.md` önceliklidir).
3. `Customizations` panelinden kuralların aktivasyon modunu kontrol et (Always On / Glob / Model Decision / Manual).
4. İlk oturumu `docs/todo/00-INDEX.md` ile başlat.

## Demo
Bağımlılıklar kurulduktan sonra `pnpm demo` sentetik demoyu `http://localhost:3000` adresinde açar. `pnpm demo:reset` demo verisini sıfırlar. Sunum akışı: `docs/demo/sunum-akisi.md`.

Docker ile: `docker compose -f docker-compose.demo.yml up --build`. Teslim paketi: `docs/teslim/README.md`. Sürüm notları: `CHANGELOG.md`.

Kaynak kod kapalı ve üniversiteye ait teslim olarak varsayılır; aksi yazılı istenirse değiştirilir.

## Çalışma Düzeni (token dostu)
- **Her oturumda TEK faz.** Agent'a sadece o fazın dosyasını ver: `@docs/todo/03-auth.md`.
- Her görev bitince `[ ]` → `[x]` yap, oturumu kapat, yenisini aç (bağlam şişmesini önler).
- Büyük raporu (`intibakai_proje_raporu.md`) agent'a tekrar tekrar yükletme; kararlar `docs/decisions.md` içine özetlenir.
- Tek seferde "tüm uygulamayı yaz" deme. Önce **Plan**, sonra uygulama.

## Dosya Haritası
| Yol | Amaç |
|---|---|
| `AGENTS.md` | Kısa, her zaman yüklenen proje kuralları |
| `.agents/rules/*.md` | Güvenlik, performans, UX, token kuralları (her dosya < 12.000 karakter) |
| `.agents/workflows/*.md` | `/yeni-ozellik`, `/guvenlik-denetimi`, `/yayin-oncesi` slash komutları |
| `.agents/skills/` | İhtiyaç anında yüklenen beceriler |
| `docs/todo/` | Fazlara bölünmüş TODO listeleri |

> Not: Antigravity sürümleri arasında klasör adı `.agent/` ↔ `.agents/` olarak değişti. Güncel sürüm `.agents/` kullanır, eski `.agent/` desteklenir. Panelde görünmüyorsa klasör adını değiştir.
