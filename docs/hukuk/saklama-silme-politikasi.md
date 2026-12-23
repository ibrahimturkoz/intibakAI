# İntibakAI saklama ve silme politikası (TASLAK)

Durum: **Onay bekliyor**. X gün değeri hukuk + Öğrenci İşleri kararıdır.  
Üniversite genel politikası: YÖD-0006. Öğrenci aydınlatmasında bazı öğrenci verileri için 101 yıla kadar saklama geçer; bu, **resmî öğrenci dosyası** içindir. İntibakAI kopyaları amaçla sınırlı ve daha kısa tutulur.

## Önerilen süreler
| Veri | Süre | İmha |
|---|---|---|
| Ham yüklenen belge + OCR metni | Kesin karar + itirazın kapanması + **90 gün** (X) | Silme |
| AI önerisi, komisyon gerekçesi (sistem içi) | Aynı X | Silme veya anonimleştirme |
| Resmî YK kararı / transkripte işlenen sonuç | Üniversite arşiv süresi (YÖD-0006) | ÖİDB süreci |
| Başvuru yapılmadan yüklenen taslak | 30 gün | Silme |
| Güvenlik logları (kişisel veri içeren) | 2 yıl | Silme |
| Altın set / pilot ölçüm kopyası | Anonim; proje bitimi + 2 yıl veya onaylı süre | Anonim kalır; eşleme anahtarı ayrı kasada, X sonunda silinir |
| Yedekler | Canlı silmeden sonra en geç 35 gün | Yedek döngüsü |

## İlkeler
- Amaç bitince sil, yok et veya anonimleştir (KVKK md. 7).
- İlgili kişi talebi: md. 11 ve 13; yasal saklama zorunluluğu varsa gerekçeli ret.
- Silme: birincil depo, nesne depolama, arama indeksi, kuyruk, önbellek.
- İmha tutanağı: tarih, veri kategorisi, yöntem, uygulayan.

## Teknik karar (3B) – Kapatıldı / Karara Bağlandı
Karar kesinleştikten `RETENTION_DAYS` (varsayılan 90) sonra kişisel alanlar anonimleştirilir, ham transkript/PDF depodan silinir, anonim karar kaydı istatistik ve model değerlendirmesi için kalır. Hukuk onayı ve imha tutanağı ayrıdır.

## Onay
X = 90 gün. Log süresi = 2 yıl. (Takım kararı 2026-12-24; hukuk + ÖİDB onayı bekliyor.) Onaylayan: ________  Tarih: ________
