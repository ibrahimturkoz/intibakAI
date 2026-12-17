# Faz 00 – Hazırlık (kod yazmadan önce)
## Hukuk & Uyum
- [ ] KVKK aydınlatma metni + açık rıza metni taslağı (hukuk müşaviri onayı)
- [ ] VERBİS/veri sorumlusu rolü netleştir (BARÜ mü, takım mı?)
- [ ] Yurt dışı AI sağlayıcısına veri aktarımı: hukuki dayanak, sözleşme, "eğitimde kullanılmaz" ayarı → alternatif: yerel/AB bölgeli model
- [ ] Kişisel veri envanteri (hangi alan, neden, ne kadar saklanır)
- [ ] Saklama ve silme politikası (örn. karar sonrası X gün)
- [ ] Ders içerikleri/transkript telif ve kullanım izinleri
## Ürün & Mevzuat
- [ ] BARÜ intibak yönetmeliği + YÖK ilgili metinler → kural tablosu (sürümlü, JSON/YAML)
- [ ] Başarı metrikleri tanımla (ör. OCR doğruluğu, öneri-karar uyumu, işlem süresi) ve **ölçüm yöntemi**
- [ ] Pilot kapsamı: 1 fakülte, 50-100 geçmiş başvuru (anonimleştirilmiş)
- [ ] **Altın veri seti (golden set):** komisyonun verdiği gerçek kararlar → AI değerlendirmesi için
## Teknik Kararlar
- [ ] `docs/decisions.md` açık maddelerini kapat (ORM, model, SSO, barındırma)
- [ ] Tehdit modeli (STRIDE) – 1 sayfa: varlıklar, saldırganlar, yüzeyler
- [ ] Maliyet tahmini: LLM + OCR + altyapı / başvuru başına
## Bitti Tanımı
- [ ] Hukuki onay ve karar tablosu tamam; pilot veri hazır
