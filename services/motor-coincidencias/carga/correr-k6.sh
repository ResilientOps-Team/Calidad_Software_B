#!/usr/bin/env bash
# Corre la prueba de carga k6 (MOT-17) contra un motor ya en marcha.
# Uso (con ./build-rel/motor corriendo, compilado en Release):
#   services/motor-coincidencias/carga/correr-k6.sh
#   ATED_K6_RPS=100 ATED_K6_DURACION=2m services/motor-coincidencias/carga/correr-k6.sh
# Deja el reporte en services/motor-coincidencias/carga/reportes/.
# Sale con código 99 si algún umbral no se cumple (p95 de /comparar <= 300 ms,
# p95 de /agrupar con 10 000 registros < 2 s, errores < 1 %).

set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reportes

export ATED_MOTOR_URL="${ATED_MOTOR_URL:-http://localhost:8082}"
export ATED_K6_RPS="${ATED_K6_RPS:-50}"
export ATED_K6_DURACION="${ATED_K6_DURACION:-1m}"
export ATED_K6_LOTE="${ATED_K6_LOTE:-10000}"
export ATED_K6_REPORTES=./reportes

# k6 local si está instalado; si no, el contenedor oficial con la red del host
# (el motor corre en localhost, fuera del compose).
if command -v k6 > /dev/null 2>&1; then
  exec k6 run motor.js
fi

exec docker run --rm --network host \
  -v "$(pwd):/k6" -w /k6 \
  -e ATED_MOTOR_URL -e ATED_K6_RPS -e ATED_K6_DURACION -e ATED_K6_LOTE \
  -e ATED_K6_REPORTES=/k6/reportes \
  --user "$(id -u 2>/dev/null || echo 0):$(id -g 2>/dev/null || echo 0)" \
  grafana/k6:0.55.0 run /k6/motor.js
