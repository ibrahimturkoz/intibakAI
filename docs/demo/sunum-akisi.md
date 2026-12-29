# Demo sunum akışı

Tüm veriler sentetiktir. AI yalnız öneri üretir, nihai karar komisyonundur.

Docker ile çalıştırmak için: `docs/teslim/demo-ortami.md`.

## Hazırlık

İlk kurulumda `uv sync --all-packages` ve `pnpm install` çalıştırın.

```sh
pnpm demo:reset
pnpm demo
```

İlk açılışta arayüz derlenir; sunumdan önce bir kez çalıştırın. Tarayıcıda `http://localhost:3000` adresini açın. `pnpm demo:reset` komutunu demo kapalıyken çalıştırın. Bu komut yalnızca `apps/api/data/demo` altındaki demo verisini yeniler.

Başlangıçta beş gönderilmiş örnek başvuru (muafiyet, DGS, yatay geçiş, belirsiz eşleme, eksik Türkçe içerik) ve bir taslak hazırdır. Hiçbirinde komisyon kararı yoktur.

## Akış

1. **Öğrenci:** Üst çubuktan **Öğrenci** seçin. Taslak başvuruyu açın, türü seçin, **2. Belge** adımında bir sentetik senaryo seçin, **3. Eşleme** adımını gösterin ve **4. Gönder** ile başvuruyu gönderin.
2. **Öneri:** Durum takibinde yapay zeka önerisini gösterin. Bunun karar olmadığını vurgulayın.
3. **Komisyon:** Üst çubuktan **Komisyon** seçin. Bir başvuruyu açın; kaynak ve hedef dersi, gerekçeyi, not dönüşümünü ve kaynak belgeyi gösterin.
4. **Belirsiz durum:** "Komisyona bırak" yazan başvuruyu ve eksik evrak uyarılı başvuruyu açın.
5. **Karar:** Gerekçe yazıp **Onay** veya **Red** seçin, ardından **İncelemeyi kapat** deyin.
6. **Rapor:** **Rapor üret** ile PDF ve Excel çıktısını indirin. Çıktılarda DEMO ibaresi vardır. Doğrulama bağlantısını açın.
7. **Öğrenciye dönüş:** Öğrenci rolünde sonucu ve raporu gösterin.
8. **Yönetici:** İsteğe bağlı olarak **Yönetici** rolünde kuralları ve denetim kayıtlarını gösterin.

## Sınırlar

- Ölçümler sentetik regresyondur: `docs/kalite/olcum-raporu-asama-a.md`. Gerçek doğruluk iddiası yoktur.
- Eşleştirme şu an sözcük örtüşmesine dayanır ve sahte model kullanılır.
- Belge yükleme ve OCR demo modunda kapalıdır.
- Lisansüstü başvurular kapsam dışıdır.
- Bilinen sorunlar: `docs/kalite/hata-butcesi-bilinen-sorunlar.md`.

## Sunum sonrası

Hocanın geri bildirimini not edin. Demo verisini `pnpm demo:reset` ile sıfırlayabilirsiniz.
