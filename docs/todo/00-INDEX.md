# İntibakAI – TODO Ana Dizin
Süre: 12 hafta (~300 saat) + güvenlik/performans/test fazları işin içine dağıtılır.
Kural: **Her oturumda tek faz dosyası aç.** Bitince `[x]`.

| Faz | Dosya | Hafta | Öncelik |
|---|---|---|---|
| 00 | `00-hazirlik.md` – hukuk, KVKK, kararlar, veri seti | 0 | 🔴 |
| 01 | `01-altyapi.md` – repo, CI/CD, ortamlar | 1 | 🔴 |
| 02 | `02-veritabani.md` – şema, migration, yedek | 1-2 | 🔴 |
| 03 | `03-auth.md` – kimlik, RBAC, MFA | 2 | 🔴 |
| 04 | `04-belge-ocr.md` – yükleme, güvenli işleme, OCR | 3-4 | 🔴 |
| 05 | `05-rag.md` – embedding, Qdrant | 5-6 | 🟠 |
| 06 | `06-multi-agent.md` – ajanlar, değerlendirme | 7-8 | 🟠 |
| 07 | `07-frontend-ux.md` – arayüz | 9-10 | 🟠 |
| 08 | `08-raporlama.md` – karekodlu PDF | 11 | 🟠 |
| 09 | `09-guvenlik-sertlestirme.md` | 11-12 | 🔴 |
| 10 | `10-performans-olcek.md` | 11-12 | 🔴 |
| 11 | `11-test-kalite.md` (tüm fazlarda sürer) | 1-12 | 🔴 |
| 12 | `12-yayin-operasyon.md` | 12+ | 🔴 |

> Güvenlik/performans/test **sona bırakılmaz**: her fazın "Bitti Tanımı" bu dosyalardaki ilgili maddeleri içerir.

## Raporda Eksik Kalan (eklendi)
KVKK/hukuk süreci · prompt injection savunması · dosya yükleme güvenliği · kuyruk/ölçek mimarisi · AI değerlendirme (eval) seti · erişilebilirlik · gözlemlenebilirlik · yedek/felaket kurtarma · denetim izi · maliyet kontrolü · mevzuat sürümleme · pilot/geri bildirim · yük testi.
