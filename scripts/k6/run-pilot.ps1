$ErrorActionPreference = "Stop"
$base = if ($env:BASE_URL) { $env:BASE_URL } else { "http://127.0.0.1:8000" }
Write-Host "k6 pilot against $base"
k6 run -e BASE_URL=$base -e APPLICATIONS=20 -e MODE=batch scripts/k6/pilot.js
k6 run -e BASE_URL=$base -e APPLICATIONS=50 -e MODE=batch scripts/k6/pilot.js
k6 run -e BASE_URL=$base -e MODE=endurance scripts/k6/pilot.js
