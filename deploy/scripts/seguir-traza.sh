#!/usr/bin/env bash
# Sigue una petición por todos los servicios usando su trace_id (PLT-27).
# Uso (desde deploy/, con `docker compose up -d` ya levantado):
#   ./scripts/seguir-traza.sh              # envía una petición de prueba por el gateway y la sigue
#   ./scripts/seguir-traza.sh <trace_id>   # sigue una traza existente (32 caracteres hex)
# Variables: ATED_GATEWAY_URL (http://localhost:8080), ATED_LOKI_URL (http://localhost:3100).

set -u
GW="${ATED_GATEWAY_URL:-http://localhost:8080}"
LOKI="${ATED_LOKI_URL:-http://localhost:3100}"

hex() { od -An -N"$1" -tx1 /dev/urandom | tr -d ' \n'; }

if [ $# -ge 1 ]; then
  traza="$1"
  if ! [[ "$traza" =~ ^[0-9a-f]{32}$ ]]; then
    echo "El trace_id debe tener 32 caracteres hexadecimales en minúscula"; exit 2
  fi
else
  traza="$(hex 16)"
  echo "Enviando una petición de prueba con trace_id $traza"
  token=$(curl -s --max-time 5 -X POST "$GW/auth/token" -H 'Content-Type: application/json' \
    -d '{"usuario": "traza", "rol": "operador"}' | sed -n 's/.*"access_token": *"\([^"]*\)".*/\1/p')
  codigo=$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 -X POST "$GW/api/v1/eventos" \
    -H "Authorization: Bearer $token" -H 'Content-Type: application/json' \
    -H "traceparent: 00-$traza-$(hex 8)-01" \
    -d '{"tipo":"administracion_medicamento","medicamento":"aspirina 100 mg","profesional_id":"CMP-012345",
         "especialidad":"medicina general","lat":-15.8402,"lon":-70.0219,"timestamp":"2026-11-30T09:15:00-05:00"}')
  echo "  POST /api/v1/eventos → $codigo"
  echo "  Esperando a que los logs lleguen a Loki..."
  sleep 8
fi

consulta="{proyecto=\"ated\"} |= \"$traza\""
respuesta=$(curl -sG --max-time 10 "$LOKI/loki/api/v1/query_range" \
  --data-urlencode "query=$consulta" --data-urlencode "since=6h" \
  --data-urlencode "limit=500" --data-urlencode "direction=forward")

if [ -z "$respuesta" ]; then
  echo "Loki no respondió en $LOKI: ¿está levantado el compose?"; exit 1
fi

echo
echo "Recorrido de la petición $traza"
python_cmd=$(command -v python3 || command -v python || true)
if [ -n "$python_cmd" ] && "$python_cmd" -c "import sys" > /dev/null 2>&1; then
  printf '%s' "$respuesta" | "$python_cmd" -c '
import json, sys, datetime
datos = json.load(sys.stdin)["data"]["result"]
lineas = []
for flujo in datos:
    servicio = flujo["stream"].get("servicio", "?")
    for ns, texto in flujo["values"]:
        try:
            evento = json.loads(texto)
            mensaje = evento.get("message") or "{} {} → {}".format(
                evento.get("RequestMethod", ""), evento.get("RequestPath", ""), evento.get("DownstreamStatus", ""))
        except ValueError:
            mensaje = texto
        lineas.append((int(ns), servicio, mensaje.strip()))
for ns, servicio, mensaje in sorted(lineas):
    hora = datetime.datetime.fromtimestamp(ns / 1e9).strftime("%H:%M:%S.%f")[:-3]
    print(f"  {hora}  {servicio:<22} {mensaje[:110]}")
servicios = sorted({s for _, s, _ in lineas})
lista = ", ".join(servicios) if servicios else "ninguno"
print()
print(f"La petición pasó por {len(servicios)} servicio(s): {lista}")
'
else
  servicios=$(printf '%s' "$respuesta" | grep -o '"servicio":"[^"]*"' | sort -u | cut -d'"' -f4 | tr '\n' ' ')
  echo "  Servicios con ese trace_id: ${servicios:-ninguno}"
fi
echo
echo "En Grafana: http://localhost:3000/d/ated-logs?var-trace_id=$traza&from=now-1h"
