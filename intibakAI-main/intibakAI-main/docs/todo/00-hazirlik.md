# Faz 00 – Hazırlık (kod yazmadan önce)
## Hukuk & Uyum
- [ ] KVKK aydınlatma metni + açık rıza metni taslağı (hukuk müşaviri onayı) (Onay bekliyor) — `docs/hukuk/kvkk-aydinlatma-taslak.md`, `docs/hukuk/kvkk-acik-riza-taslak.md`
- [ ] VERBİS/veri sorumlusu rolü netleştir (BARÜ mü, takım mı?) (Onay bekliyor) — `docs/hukuk/verbis-veri-sorumlusu.md`
- [ ] Yurt dışı AI sağlayıcısına veri aktarımı: hukuki dayanak, sözleşme, "eğitimde kullanılmaz" ayarı → alternatif: yerel/AB bölgeli model (Onay bekliyor) — `docs/hukuk/yurtdisi-ai-veri-aktarimi.md`
- [ ] Kişisel veri envanteri (hangi alan, neden, ne kadar saklanır) (Onay bekliyor) — `docs/hukuk/kisisel-veri-envanteri.md`
- [ ] Saklama ve silme politikası (örn. karar sonrası X gün) (Onay bekliyor) — `docs/hukuk/saklama-silme-politikasi.md`
- [ ] Ders içerikleri/transkript telif ve kullanım izinleri (Onay bekliyor) — `docs/hukuk/telif-kullanim-izinleri.md`
## Ürün & Mevzuat
- [x] BARÜ intibak yönetmeliği + YÖK ilgili metinler → kural tablosu (sürümlü, JSON/YAML) — `docs/mevzuat/intibak-kurallari.yaml`
- [x] Başarı metrikleri tanımla (ör. OCR doğruluğu, öneri-karar uyumu, işlem süresi) ve **ölçüm yöntemi** — `docs/urun/basari-metrikleri.md`
- [ ] Pilot kapsamı: 1 fakülte, 50-100 geçmiş başvuru (anonimleştirilmiş) (Onay bekliyor) — `docs/urun/pilot-kapsami.md`
- [ ] **Altın veri seti (golden set):** komisyonun verdiği gerçek kararlar → AI değerlendirmesi için (Onay bekliyor) — `docs/urun/golden-set.md`
## Teknik Kararlar
- [ ] `docs/decisions.md` açık maddelerini kapat (ORM, model, SSO, barındırma) (Onay bekliyor) — ORM, model kimliği, 1A/2A/3B kapatıldı; gerçek SSO (BT) ve barındırma sağlayıcısı bekliyor
- [x] Tehdit modeli (STRIDE) – 1 sayfa: varlıklar, saldırganlar, yüzeyler — `docs/guvenlik/tehdit-modeli-stride.md`
- [x] Maliyet tahmini: LLM + OCR + altyapı / başvuru başına — `docs/maliyet/maliyet-tahmini.md`
## Bitti Tanımı
- [ ] Hukuki onay ve karar tablosu tamam; pilot veri hazır (Onay bekliyor)
