# Faz 00 – Hazırlık (kod yazmadan önce)
## Hukuk & Uyum
- [ ] KVKK aydınlatma metni + açık rıza metni taslağı (hukuk müşaviri onayı) (Onay bekliyor; ertelendi) — `docs/hukuk/kvkk-aydinlatma-taslak.md`, `docs/hukuk/kvkk-acik-riza-taslak.md` · yurt dışı rıza kutusu kaldırıldı
- [ ] VERBİS/veri sorumlusu rolü netleştir (BARÜ mü, takım mı?) (Onay bekliyor) — `docs/hukuk/verbis-veri-sorumlusu.md` · takım kararı: sorumlu BARÜ, işletim BARÜ Bilgi İşlem, takım geliştirici; VERBİS kaydı KVKK birimine sorulacak
- [ ] Yurt dışı AI sağlayıcısına veri aktarımı: hukuki dayanak, sözleşme, "eğitimde kullanılmaz" ayarı → alternatif: yerel/AB bölgeli model (Onay bekliyor) — `docs/hukuk/yurtdisi-ai-veri-aktarimi.md` · seçildi: Azure OpenAI AB Data Zone; DPA/standart sözleşme bekliyor
- [ ] Kişisel veri envanteri (hangi alan, neden, ne kadar saklanır) (Onay bekliyor) — `docs/hukuk/kisisel-veri-envanteri.md` · alanlar tamam, OCR yerel
- [ ] Saklama ve silme politikası (örn. karar sonrası X gün) (Onay bekliyor) — `docs/hukuk/saklama-silme-politikasi.md` · takım kararı: X=90 gün, log 2 yıl
- [ ] Ders içerikleri/transkript telif ve kullanım izinleri (Onay bekliyor) — `docs/hukuk/telif-kullanim-izinleri.md` · süre: pilot + 2 yıl, yeniden kullanım yok; izin veren birim pilot fakültesine bağlı
## Ürün & Mevzuat
- [x] BARÜ intibak yönetmeliği + YÖK ilgili metinler → kural tablosu (sürümlü, JSON/YAML) — `docs/mevzuat/intibak-kurallari.yaml`
- [x] Başarı metrikleri tanımla (ör. OCR doğruluğu, öneri-karar uyumu, işlem süresi) ve **ölçüm yöntemi** — `docs/urun/basari-metrikleri.md`
- [ ] Pilot kapsamı: 1 fakülte, 50-100 geçmiş başvuru (anonimleştirilmiş) (Onay bekliyor) — `docs/urun/pilot-kapsami.md` · hedef 100 başvuru; fakülte ve BARÜ irtibatı belirlenecek
- [ ] **Altın veri seti (golden set):** komisyonun verdiği gerçek kararlar → AI değerlendirmesi için (Onay bekliyor) — `docs/urun/golden-set.md` · sentetik örnek: `docs/urun/golden-set-sentetik.json`; gerçek veri pilot fakültesine bağlı
## Teknik Kararlar
- [ ] `docs/decisions.md` açık maddelerini kapat (ORM, model, SSO, barındırma) (Onay bekliyor) — ORM, sağlayıcı (Azure OpenAI AB), barındırma (BARÜ Bilgi İşlem) kapatıldı; model pilot sonrası, gerçek SSO BT'den bekleniyor
- [x] Tehdit modeli (STRIDE) – 1 sayfa: varlıklar, saldırganlar, yüzeyler — `docs/guvenlik/tehdit-modeli-stride.md`
- [x] Maliyet tahmini: LLM + OCR + altyapı / başvuru başına — `docs/maliyet/maliyet-tahmini.md`
## Bitti Tanımı
- [ ] Hukuki onay ve karar tablosu tamam; pilot veri hazır (Onay bekliyor)

## Dış bekleyenler (takımın elinde olmayan)
1. Hukuk müşaviri / KVKK Komisyonu: KVKK metinleri, VERBİS, envanter, saklama, telif onayı
2. BARÜ KVKK birimi: VERBİS'te muafiyet faaliyeti var mı?
3. BARÜ: pilot fakültesi + veri irtibat kişisi → telif izni + golden set
4. Microsoft: Azure OpenAI DPA / KVKK standart sözleşmesi + "eğitimde kullanılmaz" taahhüdü
5. BARÜ BT: SSO bilgileri + sunucu kapasitesi (yerel OCR dahil)

## Sonraki kod fazına not
- `LLM_PROVIDER` şu an `mock|openai|gemini|local`; Azure OpenAI sağlayıcısı eklenmeli.
