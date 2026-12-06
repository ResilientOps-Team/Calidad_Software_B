#!/usr/bin/env bash
# Corre la prueba de carga k6 (PLT-25) contra el gateway del compose, dentro de la red `ated`.
# Uso (con `docker compose up -d` ya levantado):
#   deploy/carga/correr-k6.sh
#   ATED_K6_RPS=50 ATED_K6_DURACION=2m deploy/carga/correr-k6.sh
#   ATED_K6_ENDPOINTS=ping,indicadores,ciudadano deploy/carga/correr-k6.sh
# Deja el reporte en deploy/carga/reportes/k6-resumen.md y .json.
# Sale con código 99 si algún endpoint no cumple el SLO (p95 < 300 ms, errores < 1 %).

set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reportes

carpeta="$(pwd)"
# Git Bash en Windows: Docker necesita la ruta de Windows y que no se conviertan las rutas.
if command -v cygpath > /dev/null 2>&1; then
  carpeta="$(cygpath -w "$carpeta")"
  export MSYS_NO_PATHCONV=1
fi

exec docker run --rm --network ated \
  -v "${carpeta}:/k6" \
  -e ATED_GATEWAY_URL="${ATED_GATEWAY_URL:-http://gateway:8080}" \
  -e ATED_K6_ENDPOINTS="${ATED_K6_ENDPOINTS:-ping,indicadores,registrar-evento}" \
  -e ATED_K6_RPS="${ATED_K6_RPS:-20}" \
  -e ATED_K6_DURACION="${ATED_K6_DURACION:-1m}" \
  -e ATED_K6_REPORTES=/k6/reportes \
  --user "$(id -u 2>/dev/null || echo 0):$(id -g 2>/dev/null || echo 0)" \
  grafana/k6:0.55.0 run /k6/gateway.js
