# Hata bütçesi ve bilinen sorunlar

Durum: pilot öncesi. Canlı trafik yok; hata bütçesi tüketimi **ölçülecek**.

## Hata bütçesi

Kaynak hedefler: `docs/performans/pilot-hedefler.md`. Yeni yüzde hedefi eklenmedi.

| Gösterge                              | Bütçe               | İhlalde yapılacak                        |
| ------------------------------------- | ------------------- | ---------------------------------------- |
| AI çıktısının karar kaydı oluşturması | 0                   | Birleştirme durur, hemen düzeltilir      |
| Kaynaksız iddia / uydurma ders        | 0                   | Birleştirme durur, hemen düzeltilir      |
| Kural ihlali                          | 0                   | Birleştirme durur, hemen düzeltilir      |
| Yetki matrisi ihlali                  | 0                   | Birleştirme durur, hemen düzeltilir      |
| Erişilebilirlik (WCAG 2.2 A/AA axe)   | 0 ihlal             | Birleştirme durur                        |
| 50 başvuruluk pilot koşusunda hata    | Faz 10 hedefi: < %1 | Pilot koşusu durdurulur, neden incelenir |
| Canlı ortam hata bütçesi              | ölçülecek           | Faz 12 kurumsal kapıda belirlenir        |

Bütçe aşılırsa yeni özellik yerine düzeltme önceliklidir. Her aşım aşağıdaki listeye kaydedilir.

## Bilinen sorunlar

| #   | Sorun                                                                                                        | Etki                                                   | Durum                                                     |
| --- | ------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------ | --------------------------------------------------------- |
| 1   | Eşleştirici LLM çıktısını kullanmıyor; puanlar sözcük örtüşmesiyle (Jaccard) hesaplanıyor                    | Eş anlamlı ve farklı dildeki içerikler düşük puan alır | Açık; model yolu md. 35–38 bekliyor                       |
| 2   | Başvuru taslağı sentetik senaryodan geliyor; yüklenen belgeden çıkarılan dersler öneri motoruna aktarılmıyor | Uçtan uca akış yalnızca sentetik veriyle çalışıyor     | Açık; Aşama B öncesi ele alınmalı                         |
| 3   | Rapor üretimi yalnızca sentetik başvurular için açık (`synthetic_only`)                                      | Gerçek başvuru raporu üretilemez                       | Bilinçli kapı                                             |
| 4   | Komisyon ekranındaki istisna kayıtları öneri motorunu yeniden çalıştırmıyor                                  | İstisna raporda görünür, öneri satırı değişmez         | Açık                                                      |
| 5   | Taranmış OCR koşusu yapılmadı                                                                                | OCR CER ölçülecek                                      | Worker imajında koşulacak                                 |
| 6   | Entegrasyon testleri SQLite ve Redis uyumlu sahte sunucuyla çalışıyor                                        | PostgreSQL'e özgü davranışlar CI'da koşulmuyor         | Açık                                                      |
| 7   | Görsel regresyon ekran yapısı ve hesaplanmış stillere dayanıyor; piksel karşılaştırması yok                  | Yazı tipi ve ince hizalama farkları yakalanmayabilir   | Açık; işletim sistemleri arasında kararlılık için seçildi |
| 8   | Pillow CVE-2026-137940 (orta) için yama yok                                                                  | TIFF yüklemesi reddediliyor                            | Yama bekleniyor                                           |
| 9   | Windows'ta `next build` standalone çıktısı sembolik bağlantı izni istiyor                                    | Yerel derleme son adımda hata verebilir                | CI Linux'ta etkilenmez                                    |
| 10  | md. 5/8 yorumu yok                                                                                           | İlgili satırlar komisyona bırakılıyor                  | md. 13 bekleniyor                                         |
| 11  | Doğrulama sayfasında dosya seçici İngilizce ("Choose File")                                                   | Lokalizasyon eksikliği                                 | Bilinen; düşük öncelik                                    |
| 12  | KVKK onay durumu kontrol edilmiyor, her girişte tekrar gösteriliyor; `/kvkk/status` API'de var ama web tüketmiyor | Onaylanmış kullanıcı da her girişte KVKK/Consent ekranını görür | Bilinen; sunum sonrası ayrı iş olarak ele alınacak        |
| 13  | Yerel Windows ortamında `pnpm lint` CRLF/Prettier farkı yüzünden 70 dosyada düşebilir (`core.autocrlf=true`, `.gitattributes` yok). CI'da (`main`, run #21) bu kontrol yeşil geçiyor | Gerçek bir regresyon değil, ortam farkı. Sunumu etkilemez | Bilinen; yerel Windows notu                               |
| 14  | web-e2e görsel snapshot testleri (48/48) lab() renk serileştirme yuvarlamasıyla düşüyor (CI #18, #20, #21) | Gerçek bir layout/stil bozulması değil; Chromium neredeyse-sıfır a*/b* bileşenlerini farklı yazıyor | Tasarım commit edilince baseline'lar zaten güncellenecek, ayrıca ele alınacak |
| 15  | containers/Trivy CI işi web imajında HIGH/CRITICAL bulgularla düşüyor (Alpine busybox/ssl_client, npm CLI bağımlılıkları) | Uygulama kodunda (package.json, API imajı) 0 bulgu. Demo akışını etkilemiyor | Taban imaj güncellemesi ayrı bir iş olarak planlanacak |

## Bu fazda düzeltilenler

- Komisyon kararı sonrası öneri özeti güncellenmiyordu (durum donuyordu); `detail_of` artık canlı komisyon durumunu yansıtıyor. Doğrulandı: senaryo `8ccf0b8f...` ve `c09260bd...`.
- Tek kaynaklı 4'lük notlar ikinci kez dönüştürülüyordu; CC notu DC'ye düşüyordu.
- Kesirli 100'lük notlar not aralıklarının boşluğuna düşüyordu; okunamayan not muafiyet önerisi alıyordu.
- Arq kuyruk derinliği yanlış veri tipiyle okunuyordu.
- Geri alınıp yeniden gönderilen başvuru Arq'da bir saat boyunca işlenmiyordu.
- Geç gelen öneri işi karara bağlanmış başvuruyu yeniden açabiliyordu.
- Yetki matrisi, iç içe yönlendiricilerdeki yeni uç noktaları göremiyordu.
- Öğrenci taslağı şemasızdı ve komisyona ait gerekçe alanlarını taşıyabiliyordu.
- Taslak başvuruya komisyon istisnası yazılabiliyordu.
