# İntibakAI – TODO Ana Dizin
Süre: 12 hafta (~300 saat) + güvenlik/performans/test fazları işin içine dağıtılır.
Kural: **Her oturumda tek faz dosyası aç.** Bitince `[x]`.

Hoca formu (2026-12-28): `docs/urun/hoca-gorusmesi.md`. Faz 06–12 bu cevaplara göre yenilendi. Boş bırakılan maddeler tahminle kapatılmadı.

| Faz | Dosya | Hafta | Öncelik |
|---|---|---|---|
| 00 | `00-hazirlik.md` – hukuk, KVKK, kararlar, veri seti | 0 | 🔴 |
| 01 | `01-altyapi.md` – repo, CI/CD, ortamlar | 1 | 🔴 |
| 02 | `02-veritabani.md` – şema, migration, yedek | 1-2 | 🔴 |
| 03 | `03-auth.md` – kimlik, RBAC, MFA | 2 | 🔴 |
| 04 | `04-belge-ocr.md` – yükleme, güvenli işleme, OCR | 3-4 | 🔴 |
| 05 | `05-rag.md` – embedding, Qdrant | 5-6 | 🟠 |
| 06 | `06-multi-agent.md` – öneri motoru (sentetik; muafiyet+DGS+yatay geçiş) | 7-8 | 🟠 |
| 07 | `07-frontend-ux.md` – öğrenci/komisyon ekranı; nihai karar komisyonda | 8-9 | 🟠 |
| 08 | `08-raporlama.md` – rapor + ölçüm çıktısı (teslim: demo+rapor+ölçüm) | 9-10 | 🟠 |
| 09 | `09-guvenlik-sertlestirme.md` – gerçek veri öncesi kapı (BARÜ sunucusu, saklama açık) | 10 | 🔴 |
| 10 | `10-performans-olcek.md` – önce 10–20 / 50 başvuru pilot yükü | 10-11 | 🔴 |
| 11 | `11-test-kalite.md` – sentetik şimdi; gerçek ölçüm 10–20 sonra ≥50 | 7-12 | 🔴 |
| 12 | `12-yayin-operasyon.md` – akademik teslim; kurumsal canlı yayın ayrı kapı | 12 | 🔴 |

## 06–12 sıra (hoca cevaplarına göre)
1. **06** sentetik veriyle öneri motoru. AI karar vermez. Belirsiz ve md. 5/8 → komisyona bırak.
2. **07** komisyon ekranı: yan yana karşılaştırma, kaynak, istisna/birleştirme gerekçesi.
3. **08** rapor. Resmî çıktı türü formda boş; karekod hedefi duruyor, canlı bağ yok.
4. **11** paralel: sentetik eval şimdi; gerçek anonim örnek gelince önce 10–20, hedef 1 fakülte / 50 başvuru / golden set ≥50.
5. **09** gerçek veri kapısı: işleme yalnız BARÜ sunucusu; saklama ve log süresi Öğrenci İşleri/BT/hukuk yazana kadar kilitlenmez.
6. **10** kampüs ölçeği değil, pilot yükü. Kampüs hedefleri canlı yayın kapısına kalır.
7. **12** demo + yazılı rapor + ölçüm. Kurumsal yayın, resmi yazı ve boş form maddeleri kapanınca.

> Güvenlik/performans/test **sona bırakılmaz**: her fazın "Bitti Tanımı" bu dosyalardaki ilgili maddeleri içerir.

## Hâlâ açık (form boş veya çelişkili)
Çalışma türü · lisansüstü kapsamı · md. 5/8 yazılı yorum · pilot fakülte adı · model yolu/bütçe/sözleşme · SSO/SMTP/barındırma teyidi · ölçüm listesi ve resmi çıktı · kaynak kod ve ilk resmi yazı · saklama/log süresi · veri sorumlusu için hukuk teyidi.

## Raporda Eksik Kalan (eklendi)
KVKK/hukuk süreci · prompt injection savunması · dosya yükleme güvenliği · kuyruk/ölçek mimarisi · AI değerlendirme (eval) seti · erişilebilirlik · gözlemlenebilirlik · yedek/felaket kurtarma · denetim izi · maliyet kontrolü · mevzuat sürümleme · pilot/geri bildirim · yük testi.
