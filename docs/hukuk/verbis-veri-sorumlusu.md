# VERBİS ve veri sorumlusu rolü (TASLAK)

Durum: **Onay bekliyor** (BARÜ KVKK Komisyonu + hukuk müşaviri).  
Hoca formu md. 28 “takım / proje yürütücüsü” işaretlidir. Hukuk teyidi olmadan aşağıdaki işletim modeli **değiştirilmez**.

## Seçilen model (takım kararı, hukuk onayı bekliyor)
| Rol | Kim | Gerekçe |
|---|---|---|
| Veri sorumlusu | **Bartın Üniversitesi** | Kamu tüzel kişisi; öğrenci verisinin işleme amacını ve vasıtalarını belirler (KVKK md. 3). YÖD-0033’te Üniversite veri sorumlusu olarak yazılıdır. |
| İşletim | **BARÜ Bilgi İşlem** (kurum içi birim) | Sistemi BARÜ altyapısında işletir. Kurum içi birim ayrı tüzel kişi olmadığından **ayrı veri işleyen sayılmaz**; veri sorumlusunun parçasıdır. |
| Geliştirici | İntibakAI takımı | Yalnızca yazılım geliştirir. Gerçek veriye erişimi yoktur; geliştirme/test sentetik veya anonim veriyle yapılır. Destek için geçici erişim gerekirse gizlilik taahhüdü + veri işleyen sözleşmesi imzalanır. |
| Veri işleyen (harici) | Harici barındırma, OCR, LLM sağlayıcısı (kullanılırsa) | Veri işleyen sözleşmesi + teknik tedbirler. |

Takım kendi sunucusunda gerçek öğrenci verisi **tutmaz**. Bu değişirse rol yeniden değerlendirilir.

## VERBİS
- BARÜ kamu kurumu olarak VERBİS’e kayıt yükümlüsüdür (kayıt dönemi kamu için 01.04.2019–31.12.2021).
- İntibakAI yeni bir işleme faaliyeti ise mevcut envanter ve VERBİS bildirimi **güncellenmelidir** (amaç, alıcı grubu, yurt dışı aktarım, saklama).
- Aydınlatma, ilgili kişi başvurusu ve saklama-imha, envanterle uyumlu olmalıdır.

## Yapılacaklar (insan)
- [ ] BARÜ VERBİS kaydında öğrenci işleri / muafiyet faaliyetinin mevcut olup olmadığı teyit (BARÜ KVKK birimine sorulacak)
- [ ] İntibakAI için envanter satırı ve gerekirse VERBİS güncellemesi
- [ ] Takım ↔ Üniversite: gizlilik taahhüdü (gerçek veriye erişim gerekirse veri işleyen sözleşmesi)
- [ ] Harici sağlayıcı (barındırma/OCR/LLM) listesi ve veri işleyen sözleşmeleri

Karar: Veri sorumlusu = Bartın Üniversitesi  İşletim = BARÜ Bilgi İşlem  Veri işleyen (harici) = ________  Tarih: ________  Hukuk onayı: ________
