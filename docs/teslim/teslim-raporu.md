# Bartın Üniversitesi – İntibakAI akademik teslim raporu

**AI yalnız öneri üretir, nihai karar komisyonundur.**

- Sürüm: 0.12.0 (Faz 12, Kapı A)
- Tarih: 2026-12-29
- Kapsam: akademik teslim (demo + yazılı rapor + ölçüm, md. 2)
- Veri: yalnızca sentetik. Anonim gerçek veri izni gelmediği için kullanılmadı.
- Kurumsal canlı yayın (Kapı B): bekliyor; bu teslimin kapsamı dışındadır.

## 1. Kapsam

İntibakAI, ders denklik ve intibak başvurularında komisyona ön inceleme önerisi sunan bir karar destek sistemidir. Amaç, ön inceleme yükünün azalmasına yardımcı olmaktır.

- Başvuru türleri: ders muafiyeti, DGS ve yatay geçiş (md. 6).
- Akış: öğrenci başvurusu → AI önerisi → komisyon incelemesi ve kararı → karar destek raporu.
- Çıktılar: karekodlu PDF, Excel karar tablosu ve kişisel veri içermeyen doğrulama sayfası.
- Kapsam dışı: lisansüstü başvurular (md. 5 çelişkili), canlı başvuru, gerçek öğrenci verisi, kurumsal e-imza.

## 2. Yöntem

| Katman | Uygulama |
|---|---|
| Arayüz | Next.js 15, React 19; öğrenci sihirbazı ve komisyon karşılaştırma ekranı |
| Sunucu | FastAPI, SQLAlchemy; rol tabanlı yetki ve denetim izi |
| Öneri motoru | LangGraph: ayrıştırma → eşleştirme → kural denetimi → özet |
| Kurallar | Sürümlü `docs/mevzuat/intibak-kurallari.yaml` (sürüm `1.0.1`) |
| Model | `mock/mock-local`; dış model kapalı (md. 35–38) |
| Rapor | Faz 08 şablonu; SHA-256 özet ve sunucu imzası |

Öneri motoru her satırda kaynak belgeyi ve gerekçeyi gösterir. Belirsiz eşlemeler ve md. 5/8 yorumu bekleyen durumlar "komisyona bırak" olarak işaretlenir. Ham not, kullanılan dönüşüm tablosu ve dönüşmüş not birlikte verilir. Rapor yalnızca komisyon incelemesi kapatıldıktan sonra üretilir.

## 3. Örnek karar destek raporu (Faz 08 şablonu)

Bu örnek `synth-muafiyet-ok` sentetik senaryosundan üretilmiştir. Gerçek veya anonim vaka içermez.

| Alan | Değer |
|---|---|
| Kurum | Bartın Üniversitesi |
| Başlık | İntibak / denklik karar destek raporu |
| Başvuru türü | Ders muafiyeti |
| Kural sürümü | 1.0.1 |
| Komisyon durumu | Komisyon işlemi kaydedildi |

### Ders eşleşme tablosu

AI önerisi ile komisyon kararı ayrı sütunlardadır. Öneri karar değildir.

| Kaynak ders | Hedef ders | AI önerisi | AI gerekçesi | Komisyon kararı | Komisyon gerekçesi | Ham not | Kullanılan tablo | Dönüşmüş not |
|---|---|---|---|---|---|---|---|---|
| MAT101 Matematik I | BARU-MAT101 Matematik 1 | Muafiyet önerisi | İçerik uyumu haftalık konular, kazanımlar ve konu+AKTS/saat sinyalleriyle hesaplandı. | Onay | Sentetik örnek: komisyon satırı inceledi. | BB | YÖK 4'lük dönüşüm | BB / 76.67 |

### İstisna, birleştirme ve çoklu hedef

Kayıtlı istisna yok. İstisna kaydedildiğinde türü ve komisyon gerekçesi bu bölümde yer alır.

Sistem rapor kopyası resmî öğrenci dosyasından ayrıdır. Resmî dosya YÖD-0006 sürecinde kalır.

## 4. Ölçüm sonuçları (Faz 11 sırasıyla)

Kaynak: `docs/kalite/olcum-raporu-asama-a.md`. Sonuçlar sentetik regresyondur; gerçek başvurular için doğruluk iddiası içermez.

- Kural sürümü: `1.0.1`
- Model kimliği: `mock/mock-local` (prompt `v1`)
- n başvuru (motor eval): 7, n ders: 7
- n senaryo: 10, n ders: 10
- n belge (alan çıkarımı): 5, n ders: 18

### 4.1 Ölçüm aşamaları

| Aşama | Durum | Kapsam | Not |
|---|---|---|---|
| A | tamamlandı | sentetik motor ve arayüz regresyonu | — |
| B | bekliyor | 10-20 anonim geçmiş başvuru | md. 23 BARÜ anonimleştirme teyidi ve anonim paket bekleniyor |
| C | bekliyor | 1 fakülte, 50 başvuru, golden set ≥ 50 | Aşama B tamamlanmadan başlatılmaz |

### 4.2 Aşama A – motor regresyonu

| Kontrol | Sonuç |
|---|---|
| Beklenen sentetik öneriyle eşleşen vaka | 7/7 |
| Tutarsız çıktı veren vaka | 0/7 |
| Uydurma ders veya kural | 0 |
| Kaynaksız iddia | 0 |
| Kural ihlali | 0 |
| Nihai karar yazan çıktı | 0 |
| Enjeksiyon hatası | 0 |
| Senaryo seti sapması | 0/10 |

### 4.3 Aşama A – alan çıkarımı

Çıkarıcı `transcript-v1`, metin katmanı. Eksik satır 0, fazla satır 0.

| Alan | Eşleşen | Toplam |
|---|---|---|
| course_code | 18 | 18 |
| course_name | 18 | 18 |
| ects | 18 | 18 |
| grade | 18 | 18 |

### 4.4 Aşama A – arayüz regresyonu

Ekran yapısı, erişilebilirlik (axe), etkileşim akışları ve tarayıcıda kontrast/yerleşim kontrolleri test paketinde çalışır.

### 4.5 Ölçüm eki

Liste `docs/urun/basari-metrikleri.md` ile aynıdır. Hedef yüzde yazılmamıştır.

| Metrik | Sentetik durum | Gerçek ölçüm |
|---|---|---|
| OCR karakter hata oranı (CER) | ölçülecek | ölçülecek |
| OCR alan doğruluğu | Sentetik metin katmanı: 72/72 alan eşleşti (n=5 belge). Taranmış OCR: ölçülecek | ölçülecek |
| Ders eşleme F1 | ölçülecek | ölçülecek |
| Öneri–karar uyumu | ölçülecek | ölçülecek |
| Kural ihlali | Sentetik regresyon: 0 ihlal (n=7 başvuru) | ölçülecek |
| İnsan değiştirme oranı | ölçülecek | ölçülecek |
| İşlem süresi | ölçülecek | ölçülecek |
| Komisyon süresi | ölçülecek | ölçülecek |
| Kullanılabilirlik | ölçülecek | ölçülecek |

### 4.6 Aşama B ve C

Gerçek 10–20 anonim örnek geldiğinde Aşama B, ardından Aşama C aynı şablonla eklenir. Veri yalnızca BARÜ ortamında işlenir (md. 25).

## 5. Sınırlar

- Demo sahte (mock) model kullanır; eşleştirme sözcük örtüşmesine dayanır.
- Demo modunda belge yükleme ve OCR kapalıdır; öğrenci sentetik senaryo seçer.
- Yüklenen belgeden çıkarılan dersler henüz öneri motoruna aktarılmaz.
- Rapor üretimi yalnızca sentetik başvurular için açıktır.
- md. 5/8 için yazılı komisyon yorumu yoktur.
- Resmî çıktı türü (md. 54) ve ölçüm listesi (md. 49) formda boştur.
- Ayrı kullanılabilirlik testi yapılmadı; sunumda hoca geri bildirimi alınır.
- Ayrıntılar: `docs/kalite/hata-butcesi-bilinen-sorunlar.md`.

## 6. Teslim koşulları

- Kaynak kod kapalı ve üniversiteye ait teslim olarak varsayılır: `docs/teslim/kaynak-kod-teslimi.md`.
- İçerik izni bitiminde imha: `docs/teslim/imha-listesi.md`.
- Resmi yazı ve birim yönlendirmesi (md. 59–61): hoca onayı bekliyor. Hiçbir birime yazı gönderilmedi.
