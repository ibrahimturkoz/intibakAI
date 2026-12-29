# Penetrasyon testi planı

## Pilot öncesi (iç tarama)
- CI: CodeQL, gitleaks, pnpm audit, pip-audit, Trivy (kritik/yüksek kırıcı)
- Uygulama: IDOR, SSRF, dosya yükleme, yetki yükseltme testleri
- Bu fazda bağımsız dış pentest **yapılmaz**

## Kurumsal yayın öncesi
- Bağımsız dış penetrasyon testi
- Bulgular kapanmadan canlı başvuru açılmaz
