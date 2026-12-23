# İntibakAI kişisel veri envanteri (TASLAK)

Durum: **Onay bekliyor** (BARÜ KVKK). Süreler `saklama-silme-politikasi.md` ile birlikte kesinleşir.  
Veri sorumlusu (öneri): Bartın Üniversitesi.

| Alan | Kategori | Amaç | Hukuki sebep | Saklama (öneri) | Alıcı |
|---|---|---|---|---|---|
| Ad soyad | Kimlik | Başvuru eşleştirme | Kanun / hukuki yükümlülük | Karar + itiraz + 90 gün (İntibakAI kopyası) | Komisyon, ÖİDB |
| Öğrenci no | Kimlik / öğrencilik | Kayıt eşleştirme | Aynı | Aynı | Aynı |
| E-posta | İletişim | Bildirim, hesap | Aynı / sözleşme | Hesap kapanana kadar | Sistem |
| Program, sınıf, kayıt türü | Öğrencilik | Kural uygulaması | Kanun | Aynı | Komisyon |
| Transkript, not, AKTS | Mesleki / öğrencilik | Muafiyet değerlendirme | Kanun + hak tesisi | Aynı; resmî dosya YÖD-0006 | Komisyon, YK |
| Ders içerikleri | Mesleki | %75 içerik uyumu | Kanun | Aynı | Komisyon |
| FRM-0079 / dilekçe | Talep | Başvuru | Kanun | Aynı | Birim |
| Yüklenen PDF/görüntü | Belge | OCR | Kanun | OCR sonrası; karar+90 gün | Yerel OCR (BARÜ sunucusu; dışarı çıkmaz) |
| OCR metni | Türetilmiş | Değerlendirme | Kanun | Aynı | Sistem |
| AI önerisi + gerekçe | Türetilmiş | Karar destek | Kanun | Karar kaydı ile | Komisyon |
| Komisyon / YK kararı | İşlem | Resmî sonuç | Kanun | Üniversite arşiv süresi | ÖİDB |
| Kullanıcı adı, IP, zaman, işlem | İşlem güvenliği | Güvenlik, denetim | Meşru menfaat / kanun | 2 yıl (öneri) | BT |
| SSO kimlik iddiası | Kimlik | Oturum | Kanun | Oturum + log süresi | BT |

Özel nitelikli veri: işlenmez.  
Yurt dışı: LLM = Azure OpenAI, AB Data Zone (`yurtdisi-ai-veri-aktarimi.md`, Seçenek B). LLM'e yalnızca `PIIRedactor` sonrası ders adı, kredi, AKTS, içerik gider; kimlik alanları gitmez. Standart sözleşme imzalanmadan gerçek veri gönderilmez.  
VERBİS’e işlenecek alıcı grupları: yetkili kamu, iş ortakları/tedarikçiler, (varsa) yurt dışı.
