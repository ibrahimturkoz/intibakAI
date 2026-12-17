---
description: Kullanıcı deneyimi ve erişilebilirlik kuralları (UI işlerinde).
trigger: glob
globs: "apps/web/**/*.{tsx,css}"
---
# UX Kuralları
- Mobil öncelikli, duyarlı. Koyu/açık tema. Türkçe metin, anlaşılır dil (jargon yok), tutarlı bileşenler (Shadcn).
- Her ekranda 4 durum: **yükleniyor (skeleton), boş, hata (çözüm önerisiyle), başarı**.
- Yükleme anında anlık **Okunabilirlik Skoru** + net uyarı ("Sayfa 3 bulanık, yeniden yükleyin").
- Uzun işlem: ilerleme çubuğu + tahmini süre + sekmeyi kapatsa da devam eder + bitince e-posta/bildirim.
- Başvuru akışı adım adım (wizard), taslak otomatik kaydı, geri alınabilir işlemler.
- Karar ekranı: yan yana karşılaştırma, uyum skoru **nedenleriyle**, kaynak belge/sayfa bağlantısı, "AI önerisi – nihai karar komisyonundur" etiketi.
- Erişilebilirlik WCAG 2.2 AA: klavye ile tam kullanım, odak göstergesi, kontrast ≥ 4.5:1, ARIA etiketleri, `prefers-reduced-motion` saygısı.
- Hata mesajı teknik detay sızdırmaz; destek için referans kodu verir.
- Form: satır içi doğrulama, otomatik tamamlama, çift gönderimi engelle.
