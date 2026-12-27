# Mimari Kararlar (ADR özeti) – agent bunu okur, rapordan tekrar çıkarım yapmaz

| # | Karar | Durum |
|---|---|---|
| 1 | Monorepo: `apps/web` (Next.js), `apps/api` (FastAPI), `packages/shared` | Öneri |
| 2 | ORM: **SQLAlchemy 2 + Alembic** (API Python; Prisma Python'da resmi değil) | Karar |
| 3 | Ajan orkestrasyonu: **sadece LangGraph** (CrewAI ile ikisi birden kullanılmaz) | Öneri |
| 4 | LLM: model adı **config** (`LLM_MODEL`). Sağlayıcı **Azure OpenAI, AB Data Zone** (Seçenek B, 2026-12-24); Claude adayları çıkarıldı. Model, pilot ölçümünden (golden set) sonra Azure OpenAI kataloğundan seçilir. Koda gömülmez. Dayanak: `docs/hukuk/yurtdisi-ai-veri-aktarimi.md` | Karar (sağlayıcı); model pilot sonrası; sözleşme hukuk onayı bekliyor |
| 5 | Kuyruk: **Redis + Arq** (async, hafif). Belge işleme izole worker'da; retry + dead-letter (`intibak:documents:dead-letter`) | **Karar** (2026-12-24) |
| 6 | Depolama: S3 uyumlu özel bucket (MinIO), presigned POST, SSE-S3, lifecycle (`incoming/` 1 g, `quarantine/` 30 g, `clean/` 365 g üst sınır) | **Karar** (2026-12-24) |
| 7 | Kimlik: önce BARÜ SSO (OIDC/SAML); yoksa e-posta+MFA | Geliştirme: **2A Kapatıldı / Karara Bağlandı**; gerçek SSO BT birimi onayı bekliyor |
| 8 | Barındırma: uygulama, veritabanı, depolama ve **yerel OCR** BARÜ Bilgi İşlem sunucularında (Türkiye). Ham belge dışarı çıkmaz; yalnızca PII maskeli metin Azure OpenAI AB'ye gider. Global LLM dağıtımı kapalı. | **Karar** (2026-12-24); BT kapasite teyidi bekliyor |
| 9 | Yurt dışı AI (1A): `LLMProvider` soyutlaması + fabrika (`LLM_PROVIDER=mock\|openai\|gemini\|local`). Dış API öncesi yerel `PIIRedactor`; LLM'e yalnızca ders adı, kredi, AKTS, içerik gibi anonim alanlar gider. | **Kapatıldı / Karara Bağlandı** (teknik). Hukuki dayanak / sözleşme ayrı onay bekliyor |
| 10 | Kimlik (2A): `AUTH_MODE=mock\|local\|sso` (`local` = karar 7'deki e-posta+MFA yolu, Faz 03). Mock'ta Öğrenci ve Komisyon Başkanı oturumu. SSO için boş `SSOAuthProvider`. Endpoint/middleware yalnızca `AuthProvider` görür. | **Kapatıldı / Karara Bağlandı** (geliştirme). Gerçek SSO bilgileri BT'den bekleniyor |
| 11 | Saklama (3B): `retention_expires_at`, `anonymized_at`, `deleted_at`. Karar + `RETENTION_DAYS` (varsayılan 90) sonra PII silinir/maskelenir, ham belge depodan silinir, anonim karar kaydı kalır. | **Kapatıldı / Karara Bağlandı** (teknik). X gün ve imha tutanağı hukuk onayı ayrı |
| 12 | Yerel OCR: **Tesseract 5 (`tur+eng`) + OpenCV** ön işleme (eğiklik, gürültü, netleştirme). Metin katmanlı PDF sayfaları OCR'a girmez. PaddleOCR, pilot doğruluğu yetersiz kalırsa yeniden değerlendirilir | **Karar** (2026-12-24) |
| 13 | Embedding: yerel **BAAI/bge-m3** (dense+sparse), sürüm `5617a9f61b028005a4858fdac845db406aefb181`. Hibrit RRF; reranker `bge-reranker-v2-m3` deneme, varsayılan kapalı. Öğrenci belgesi indekslenmez; arama `institution_id` filtresi zorunlu. recall@5 hedefi sentetik sette ≥ 0.80 | **Karar** (2026-12-27) |
| 14 | Hoca formu (2026-12-28): AI yalnız öneri; teslim demo+rapor+ölçüm; sentetikle devam; pilot 1 fakülte/50 başvuru, gerçek ölçüm önce 10–20; kapsam muafiyet+DGS+yatay geçiş; gerçek veri yalnız BARÜ sunucusu. Çelişki ve boş maddeler `docs/urun/hoca-gorusmesi.md`. Form, hukuk/BT onayının yerine geçmez. Md. 28 (veri sorumlusu = takım) hukuk teyidi olmadan karar 8/VERBİS kaydını değiştirmez. | Akademik yönlendirme; açık maddeler duruyor |

## Rapordaki Düzeltilmesi Gereken İddialar
- "%99.2 OCR doğruluğu", "%100 doğrulanabilir", "<3 dk", "%95 daha hızlı" → **ölçülmeden yazma**. Pilot veriyle ölç, sonra yaz.
- "İş yükü sıfıra yakın" → karar destek sistemi olduğu için gerçekçi değil; "ön inceleme yükü azalır" de.
- AKTS "%20 sınırı" ve diğer mevzuat kuralları **yazılı mevzuattan** alınıp sürümlenmeli (hardcode yok). BARÜ yönergesi muaf AKTS tavanı **%50**; içerik uyumu **%75**. Kaynak: `docs/mevzuat/intibak-kurallari.yaml`. Hoca formu md. 9: %50 istisnası sistemde ayrıca işaretlenir. Md. 10–12 şık seçilmedi; eşikler öneri hesabında kalır, nihai hüküm komisyon/YK’dadır.
