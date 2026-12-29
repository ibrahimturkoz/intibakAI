# Yurt dışı AI sağlayıcısına veri aktarımı (TASLAK)

Durum: **Onay bekliyor** (hukuk müşaviri).  
Dayanak: KVKK md. 9; Kişisel Verilerin Yurt Dışına Aktarılması Yönetmeliği (RG 10.07.2024/32607).

## Sıra
1. Yeterlilik kararı olan ülke/sektör.
2. Yoksa uygun güvence: uluslararası sözleşme niteliğinde olmayan anlaşma + Kurul izni; bağlayıcı şirket kuralları; **Kurul standart sözleşmesi** (metin değiştirilmez; imzadan itibaren 5 iş günü içinde Kuruma bildirim); yazılı taahhütname + Kurul izni.
3. Bunlar yoksa yalnızca arızi istisnalar. Açık rıza, kamu kurumunun kamu hukuku faaliyetinde yurt dışı aktarım dayanağı olarak kullanılmaz.

ABD merkezli genel API (bölgesiz) için yeterlilik kararı varsayılmaz.

## Teknik zorunluluklar (sözleşmeye yazılacak)
- Prompt, belge ve çıktı **model eğitiminde kullanılmaz**.
- Alt işleyen listesi, silme süresi, ihlal bildirimi, denetim hakkı.
- Mümkünse **Türkiye veya AB bölgesi**; Global dağıtım kapalı.
- Loglarda ham transkript tutulmaz.

## Seçenekler
| Seçenek | Aktarım | Eğitim | Not |
|---|---|---|---|
| A. Yerel / kurum içi model | Yurt dışı yok | Kontrol bizde | Kalite ve GPU maliyeti ayrıca ölçülür |
| B. Azure OpenAI, AB Data Zone veya bölgesel | AB içi işleme; yine de md. 9 analizi gerekir | Microsoft: Azure’da satılan modellerde istem/çıktı temel model eğitimine kullanılmaz (ürün şartı + DPA; hukuk teyidi) | Global SKU kullanılmaz |
| C. Doğrudan ABD API | Yurt dışı aktarım | Sağlayıcı ayarı + sözleşme | Standart sözleşme / taahhütname olmadan **kullanılmaz** |

**Ürün önerisi:** Pilot için B veya A. C, hukuk onayı olmadan kapalı.

## Kontrol listesi
- [x] Sağlayıcı ve bölge seçildi (B – Azure OpenAI, AB Data Zone; 2026-12-24)
- [ ] DPA / standart sözleşme imzalandı ve bildirildi
- [ ] “Eğitimde kullanılmaz” ayarı ve yazılı taahhüt alındı
- [ ] Aydınlatma metnine aktarım işlendi
- [ ] VERBİS / envanter güncellendi

## Teknik karar (1A) – Kapatıldı / Karara Bağlandı
Hukuki dayanak ayrı durur. Geliştirmede `LLMProvider` + `LLM_PROVIDER` fabrikası kullanılır; dış API öncesi yerel `PIIRedactor` kişisel veriyi maskeler. LLM'e ders adı, kredi, AKTS ve içerik gider.

Karar: Seçenek B  Sağlayıcı Microsoft Azure OpenAI  Bölge AB Data Zone (Global SKU kapalı)  Tarih 2026-12-24  Hukuk onayı + standart sözleşme: bekliyor
Teknik mimari: 1A Provider Pattern + PII maskeleme  Tarih: 2026-12-23

Faz 09 kapısı: hukuk onayı ve sözleşme yokken **gerçek veya maskeli** başvuru metni dış modele gitmez. Demo mock veya yerel model kullanır. Azure AB teknik aday olarak durur; akademik form onayı (md. 35–38) sayılmaz. Kapı açılırsa: PII maskesi, eğitimde kullanılmama, AB/TR bölge, günlük maliyet limiti zorunludur.
