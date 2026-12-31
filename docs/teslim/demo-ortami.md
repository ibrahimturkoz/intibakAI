# Demo ortamı, izleme ve yedekleme

## Veri ve model

- Demo yalnızca sentetik katalog verisi kullanır. Gerçek öğrenci verisi yoktur.
- Belge yükleme kapalıdır; istemciden gelen taslak içeriği katalogdan yeniden üretilir.
- Dış model sözleşmesi olmadığı için `mock/mock-local` kullanılır. md. 35–38 Faz 09 kapısına bağlıdır.
- `DEMO_MODE`, mock dışı servisleri, gerçek veri bayrağını ve harici izlemeyi reddeder.

## Docker Compose

Gereksinim: Docker ve Compose v2. `.env` veya gizli anahtar gerekmez.

```sh
docker compose -f docker-compose.demo.yml up --build
```

Adres: `http://localhost:3000`. Port yalnızca yerel makineye açılır. API dış ağa çıkamayan iç ağdadır.

Compose doğrulaması: 2026-12-31 - başarılı, notlar: WSL Ubuntu üzerinde Docker Engine + Compose v2 ile `docker compose -f docker-compose.demo.yml up --build` ayağa kalktı; `http://localhost:3000` yanıt verdi; `demo_smoke.py` ve `tests/test_delivery.py` geçti. İlk açılışta API tohumlaması 10 sn sağlık penceresini aşabildiği için `start_period` 90 sn yapıldı.

Doğrulama (demo verisine bir sentetik başvuru ekler):

```sh
uv run --directory apps/api python -m intibak_api.demo_smoke
```

Sıfırlama:

```sh
docker compose -f docker-compose.demo.yml down -v
docker compose -f docker-compose.demo.yml up
```

Docker yoksa yerel seçenek: `pnpm demo`.

## İzleme

İzleme kurum içidir. Sentry ve OpenTelemetry kapalıdır; Next.js telemetrisi devre dışıdır. Loglar maskeli JSON olarak yalnızca yerel konteyner logunda tutulur.

```sh
docker compose -f docker-compose.demo.yml logs api
```

| Olay | İçerik |
|---|---|
| `demo_request_error` | Yöntem, rota şablonu, durum kodu |
| `unhandled_error`, `memory_job_failed` | Beklenmeyen hatalar |
| `demo_status` | `queue_depth` (kuyruk) ve `demo_cost_usd` (demo maliyeti) |

`demo_status` açılışta ve her başvuru gönderimi, inceleme kapanışı ve rapor üretiminde yazılır. Mock model kullanıldığı için dış model maliyeti 0'dır.

## Demo/sentetik veri yedekleme ve geri yükleme

Bu not yalnızca demo/sentetik verisi içindir. Yedek, git dışında tutulan `demo-yedek/demo.b64` dosyasına yazılır. Komutlar PowerShell içindir.

### Compose

```powershell
New-Item -ItemType Directory -Force demo-yedek | Out-Null
docker compose -f docker-compose.demo.yml stop
docker compose -f docker-compose.demo.yml run --rm -T --no-deps api python -m intibak_api.demo backup | Out-File -Encoding ascii demo-yedek/demo.b64
docker compose -f docker-compose.demo.yml start
```

Geri yükleme:

```powershell
docker compose -f docker-compose.demo.yml stop
Get-Content demo-yedek/demo.b64 | docker compose -f docker-compose.demo.yml run --rm -T --no-deps api python -m intibak_api.demo restore
docker compose -f docker-compose.demo.yml start
```

### Yerel demo

Demo kapalıyken:

```powershell
New-Item -ItemType Directory -Force demo-yedek | Out-Null
uv run --directory apps/api python -m intibak_api.demo backup | Out-File -Encoding ascii demo-yedek/demo.b64
Get-Content demo-yedek/demo.b64 | uv run --directory apps/api python -m intibak_api.demo restore
```

Yedek yoksa `pnpm demo:reset` veya Compose sıfırlaması başlangıç verisini yeniden oluşturur.

