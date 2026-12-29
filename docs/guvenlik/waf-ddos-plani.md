# WAF + DDoS planı

Pilot/demo: ters vekil (`deploy/nginx/default.conf`) + TLS 1.2/1.3 + IP rate limit + uygulama giriş limiti yeter.

Kampüs canlı yayını: WAF (OWASP CRS veya kurum WAF) ve DDoS koruması **canlı yayın öncesi** kurulur. Bu fazda gerçek WAF kurulmaz.

| Katman | Pilot | Canlı yayın |
|---|---|---|
| Ters vekil | nginx | nginx + kurum WAF |
| Rate limit | 10 r/s + burst 20 | WAF + uygulama |
| DDoS | kurum ağı | BT kapasite + sağlayıcı |
