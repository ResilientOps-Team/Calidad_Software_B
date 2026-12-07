#!/usr/bin/env bash
# Simulación del incidente "Terremoto en Lima" (PLT-28): con el sistema bajo carga, se cae el
# nodo `nodo-centro` de CockroachDB y una réplica del worker de notificaciones. El guion mide
# si los SLOs se mantienen, si las alertas se disparan y cuánto tarda la recuperación.
#
# Uso (desde cualquier carpeta, con el sistema levantado con eventos y notificaciones):
#   cd deploy && docker compose --profile eventos --profile notificaciones up -d
#   ./scripts/simular-incidente.sh
#
# Variables (segundos):
#   ATED_SIM_BASE=60      línea base antes de la caída
#   ATED_SIM_CAIDA=120    tiempo con el nodo y la réplica caídos
#   ATED_SIM_RPS=20       peticiones por segundo de k6 contra el gateway
#   ATED_SIM_ENDPOINTS=ping,registrar-evento   endpoints de k6 (catálogo en carga/gateway.js)
#
# Con el padrón (y el motor, que el padrón llama al importar) bajo carga (PAD-24):
#   ATED_SIM_ENDPOINTS=ping,registrar-evento,ciudadano,productores,importar ./scripts/simular-incidente.sh
#
# Deja el registro en deploy/simulacion/reportes/simulacion-<fecha>.md.
# Sale con código 1 si algún criterio no se cumple. Runbook: docs/runbooks/caida-nodo-bd.md

set -u
cd "$(dirname "$0")/.."

BASE="${ATED_SIM_BASE:-60}"
CAIDA="${ATED_SIM_CAIDA:-120}"
RPS="${ATED_SIM_RPS:-20}"
ENDPOINTS="${ATED_SIM_ENDPOINTS:-ping,registrar-evento}"
# El padrón entra en la simulación si algún endpoint de k6 es suyo.
CON_PADRON=0
case ",$ENDPOINTS," in *,ciudadano,*|*,productores,*|*,calidad-datos,*|*,importar,*) CON_PADRON=1 ;; esac
NODO=nodo-centro
WORKER=ated-notificaciones-worker-1
GATEWAY=http://localhost:8080
PROMETHEUS=http://localhost:9090
# Un intérprete que funcione: en Windows `python3` puede ser el acceso directo de la Store.
PY=""
for candidato in python3 python; do
  if "$candidato" -c "" > /dev/null 2>&1; then PY="$candidato"; break; fi
done
[ -n "$PY" ] || { echo "Se necesita Python 3 para leer las respuestas JSON"; exit 2; }

mkdir -p simulacion/reportes
inicio_txt="$(date '+%Y-%m-%d %H:%M:%S')"
reporte="simulacion/reportes/simulacion-$(date '+%Y%m%d-%H%M%S').md"
linea_tiempo="$(mktemp)"
k6_log="$(mktemp)"
T0=$SECONDS

registrar() {
  local t=$((SECONDS - T0))
  printf '| %02d:%02d | %s |\n' $((t / 60)) $((t % 60)) "$1" >> "$linea_tiempo"
  printf '[%02d:%02d] %s\n' $((t / 60)) $((t % 60)) "$1"
}

consulta() {  # valor escalar de una consulta PromQL ("" si no hay datos)
  curl -s --get "$PROMETHEUS/api/v1/query" --data-urlencode "query=$1" |
    "$PY" -c "import sys,json; r=json.load(sys.stdin)['data']['result']; print(r[0]['value'][1] if r else '')"
}

alertas_activas() {
  curl -s "$PROMETHEUS/api/v1/alerts" | "$PY" -c "
import sys,json
a=[x['labels']['alertname']+('('+x['labels'].get('nodo','')+')' if x['labels'].get('nodo') else '')
   for x in json.load(sys.stdin)['data']['alerts'] if x['state']=='firing']
print(', '.join(sorted(set(a))) or 'ninguna')"
}

muestra_api() {  # muestra_api [servicio]: p95 y códigos del último minuto, vistos por el gateway
  local servicio="${1:-eventos-trazabilidad}" p95 codigos
  p95=$(consulta "histogram_quantile(0.95, sum by (le) (rate(traefik_service_request_duration_seconds_bucket{service=\"$servicio@file\"}[1m])))")
  codigos=$(curl -s --get "$PROMETHEUS/api/v1/query" --data-urlencode "query=sum by (code) (increase(traefik_service_requests_total{service=\"$servicio@file\"}[1m]))" |
    "$PY" -c "
import sys,json
r=json.load(sys.stdin)['data']['result']
print(', '.join(f\"{x['metric']['code']}: {float(x['value'][1]):.0f}\" for x in sorted(r, key=lambda x: x['metric']['code'])) or 'sin datos')")
  if [ -n "$p95" ] && [ "$p95" != "NaN" ]; then p95="$("$PY" -c "print(f'{float(\"$p95\")*1000:.0f} ms')")"; else p95="sin datos"; fi
  echo "$servicio en el último minuto: p95 $p95 · códigos $codigos"
}

muestra_padron() {  # registrar <prefijo> la muestra del padrón, si está bajo carga
  [ "$CON_PADRON" -eq 1 ] && registrar "$1$(muestra_api padron-ciudadano)"
  return 0
}

backends_haproxy() {  # nodos que HAProxy marca UP para SQL
  curl -s "http://localhost:8404/;csv" | awk -F, '$1=="sql" && $2!="FRONTEND" && $2!="BACKEND" && $18 ~ /^UP/ {print $2}' |
    tr '\n' ' '
}

salud_nodo() {
  docker inspect -f '{{.State.Status}}{{if .State.Health}}/{{.State.Health.Status}}{{end}}' "$1" 2>/dev/null
}

token() {
  curl -s -X POST "$GATEWAY/auth/token" -H 'Content-Type: application/json' \
    -d '{"usuario": "simulacion", "rol": "funcionario"}' |
    "$PY" -c "import sys,json; print(json.load(sys.stdin)['access_token'])"
}

campana() {  # crea una campaña y espera a que termine; imprime "estado enviados/total segundos"
  local tok id t=$SECONDS respuesta
  tok="$(token)"
  respuesta=$(curl -s -X POST "$GATEWAY/api/v1/campanas" -H "Authorization: Bearer $tok" \
    -H 'Content-Type: application/json' \
    -d '{"nombre": "Simulacion PLT-28", "plantilla": "Mensaje de prueba de la simulacion.",
         "criterios": {"cultivo": "fresa", "regiones": ["LA LIBERTAD", "AREQUIPA"]}}')
  id=$(printf '%s' "$respuesta" | "$PY" -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null)
  if [ -z "$id" ]; then
    echo "error ${respuesta:0:120}"
    return 1
  fi
  while [ $((SECONDS - t)) -lt 90 ]; do
    estado=$(curl -s "$GATEWAY/api/v1/campanas/$id" -H "Authorization: Bearer $tok" |
      "$PY" -c "import sys,json; d=json.load(sys.stdin); print(d['estado'], str(d['enviados'])+'/'+str(d['total']))" 2>/dev/null)
    case "$estado" in completada*) echo "$estado $((SECONDS - t))s"; return 0 ;; esac
    sleep 2
  done
  echo "${estado:-sin respuesta} (no terminó en 90 s)"
  return 1
}

restaurar() {
  docker start "$NODO" "$WORKER" > /dev/null 2>&1 || true
}

# ---------------------------------------------------------------------------------------------
echo "Comprobaciones previas"
fallo_previo=0
curl -sf "$GATEWAY/ping" > /dev/null || { echo "  El gateway no responde en $GATEWAY"; fallo_previo=1; }
curl -sf "$PROMETHEUS/-/ready" > /dev/null || { echo "  Prometheus no responde"; fallo_previo=1; }
for n in nodo-norte nodo-centro nodo-sur; do
  [ "$(salud_nodo $n)" = "running/healthy" ] || { echo "  $n no está sano"; fallo_previo=1; }
done
[ "$(docker inspect -f '{{.State.Running}}' "$WORKER" 2>/dev/null)" = "true" ] ||
  { echo "  $WORKER no está corriendo (¿perfil notificaciones?)"; fallo_previo=1; }
curl -sf http://localhost:8083/health > /dev/null || { echo "  eventos-trazabilidad no responde (¿perfil eventos?)"; fallo_previo=1; }
if [ "$CON_PADRON" -eq 1 ]; then
  curl -sf http://localhost:8081/health > /dev/null || { echo "  padron-ciudadano no responde"; fallo_previo=1; }
  curl -sf http://localhost:8082/health > /dev/null || { echo "  motor-coincidencias no responde (el padrón lo llama al importar)"; fallo_previo=1; }
fi
if [ "$fallo_previo" -ne 0 ]; then
  echo "Levanta el sistema con: docker compose --profile eventos --profile notificaciones up -d"
  exit 2
fi
echo "  Todo listo. Duración aproximada: $((BASE + CAIDA + 90)) s"
trap restaurar EXIT

duracion_k6=$((BASE + CAIDA + 90))
ATED_K6_RPS="$RPS" ATED_K6_DURACION="${duracion_k6}s" \
  ATED_K6_ENDPOINTS="$ENDPOINTS" ./carga/correr-k6.sh > "$k6_log" 2>&1 &
pid_k6=$!

registrar "Inicio de la carga: k6 a $RPS peticiones/s durante ${duracion_k6} s ($ENDPOINTS)"

# --- 1. Línea base --------------------------------------------------------------------------
sleep 10
registrar "Línea base · HAProxy envía SQL a: $(backends_haproxy)· alertas: $(alertas_activas)"
resultado_base=$(campana) && ok_base=1 || ok_base=0
registrar "Línea base · campaña de 100 mensajes: $resultado_base"
sleep $((BASE > 10 ? BASE - 10 : 0))
registrar "Línea base · $(muestra_api)"
muestra_padron "Línea base · "

# --- 2. Incidente ---------------------------------------------------------------------------
registrar "**Incidente:** \`docker stop $NODO\` y \`docker kill $WORKER\`"
t_caida=$SECONDS
docker kill "$WORKER" > /dev/null
docker stop "$NODO" > /dev/null &
pid_stop=$!

alerta_vista=""
t_alerta=""
campana_hecha=0
while [ $((SECONDS - t_caida)) -lt "$CAIDA" ]; do
  if [ -n "$pid_stop" ] && ! kill -0 "$pid_stop" 2> /dev/null; then
    registrar "$NODO apagado (cedió sus leases en $((SECONDS - t_caida)) s)"
    pid_stop=""
  fi
  alertas="$(alertas_activas)"
  if [ -z "$alerta_vista" ] && printf '%s' "$alertas" | grep -q NodoBDCaido; then
    alerta_vista=1
    t_alerta=$((SECONDS - t_caida))
    registrar "Alerta **NodoBDCaido** disparada a los $t_alerta s de la caída"
  fi
  if [ "$campana_hecha" -eq 0 ] && [ -z "$pid_stop" ]; then
    registrar "Con $NODO y una réplica caídos · HAProxy envía SQL a: $(backends_haproxy)"
    resultado_caida=$(campana) && ok_caida=1 || ok_caida=0
    registrar "Con $NODO y una réplica caídos · campaña de 100 mensajes con 1 worker: $resultado_caida"
    campana_hecha=1
  fi
  if [ -z "${muestra_caida:-}" ] && [ $((SECONDS - t_caida)) -ge 60 ]; then
    registrar "Con $NODO caído · $(muestra_api)"
    muestra_padron "Con $NODO caído · "
    muestra_caida=1
  fi
  sleep 5
done
[ -n "$pid_stop" ] && wait "$pid_stop"
[ "$campana_hecha" -eq 1 ] || { resultado_caida="no se pudo probar"; ok_caida=0; }
registrar "Fin de la ventana de caída · alertas: $(alertas_activas)"

# --- 3. Recuperación ------------------------------------------------------------------------
registrar "**Recuperación:** \`docker start $NODO $WORKER\`"
t_recuperacion=$SECONDS
docker start "$NODO" "$WORKER" > /dev/null
trap - EXIT
t_sano=""
t_replicado=""
while [ $((SECONDS - t_recuperacion)) -lt 180 ]; do
  if [ -z "$t_sano" ] && [ "$(salud_nodo $NODO)" = "running/healthy" ]; then
    t_sano=$((SECONDS - t_recuperacion))
    registrar "$NODO sano de nuevo en $t_sano s · HAProxy envía SQL a: $(backends_haproxy)"
  fi
  if [ -n "$t_sano" ]; then
    arriba=$(consulta 'count(up{job="cockroachdb"} == 1)')
    sub=$(consulta 'sum(ranges_underreplicated)')
    if [ "${arriba:-0}" = "3" ] && [ "${sub:-1}" = "0" ]; then
      t_replicado=$((SECONDS - t_recuperacion))
      registrar "3 nodos en Prometheus y 0 rangos sub-replicados a los $t_replicado s"
      break
    fi
  fi
  sleep 5
done
[ -n "$t_replicado" ] || registrar "El cluster no volvió a 3 réplicas completas en 180 s"

registrar "Recuperado · $(muestra_api)"
muestra_padron "Recuperado · "
wait "$pid_k6"
codigo_k6=$?
registrar "Fin de la carga (k6 terminó con código $codigo_k6)"
sleep 15  # un scrape más de Prometheus
ventana=$((SECONDS - T0))
errores_5xx=$(consulta "sum(increase(traefik_entrypoint_requests_total{entrypoint=\"web\",code=~\"5..\"}[${ventana}s]))")
peticiones=$(consulta "sum(increase(traefik_entrypoint_requests_total{entrypoint=\"web\"}[${ventana}s]))")
errores_5xx=$(printf '%.0f' "${errores_5xx:-0}")
peticiones=$(printf '%.0f' "${peticiones:-0}")
registrar "Gateway: $errores_5xx respuestas 5xx de $peticiones peticiones en toda la simulación"

# --- 4. Veredicto y reporte -----------------------------------------------------------------
criterios=()
fallas=0
criterio() {  # criterio <cumple 0/1> <texto>
  if [ "$1" -eq 1 ]; then criterios+=("| ✅ | $2 |"); else criterios+=("| ❌ | $2 |"); fallas=$((fallas + 1)); fi
}
criterio "$([ "$errores_5xx" = "0" ] && [ "$peticiones" -gt 0 ] && echo 1 || echo 0)" "0 respuestas 5xx en el gateway con un nodo caído (SLO 3): $errores_5xx de $peticiones"
criterio "$([ "$codigo_k6" -eq 0 ] && echo 1 || echo 0)" "k6: p95 ≤ 300 ms y errores < 1 % por endpoint (SLO 1 y 2)"
criterio "$ok_base" "Campaña completa en la línea base: $resultado_base"
criterio "$ok_caida" "Campaña completa con el nodo y una réplica caídos: $resultado_caida"
criterio "$([ -n "$alerta_vista" ] && echo 1 || echo 0)" "Alerta NodoBDCaido disparada${t_alerta:+ a los $t_alerta s}"
criterio "$([ -n "$t_replicado" ] && echo 1 || echo 0)" "Cluster de nuevo con 3 réplicas${t_replicado:+ a los $t_replicado s de encender el nodo}"

{
  echo "# Simulación de incidente · caída de \`$NODO\` y de una réplica"
  echo
  echo "- **Fecha:** $inicio_txt"
  echo "- **Guion:** \`deploy/scripts/simular-incidente.sh\` (línea base ${BASE} s, caída ${CAIDA} s, ${RPS} peticiones/s a ${ENDPOINTS})"
  echo "- **Runbook:** [docs/runbooks/caida-nodo-bd.md](../../../docs/runbooks/caida-nodo-bd.md)"
  echo
  echo "## Resultado"
  echo
  echo "| | Criterio |"
  echo "|:-:|----------|"
  printf '%s\n' "${criterios[@]}"
  echo
  echo "## Línea de tiempo"
  echo
  echo "| Tiempo | Evento |"
  echo "|--------|--------|"
  cat "$linea_tiempo"
  echo
  echo "## Carga (k6)"
  echo
  if [ -f carga/reportes/k6-resumen.md ]; then
    sed 's/^# /### /' carga/reportes/k6-resumen.md
  else
    echo '```'; tail -n 30 "$k6_log"; echo '```'
  fi
} > "$reporte"
rm -f "$linea_tiempo" "$k6_log"

echo
printf '%s\n' "${criterios[@]}" | sed 's/^| \(.*\) | \(.*\) |$/  \1 \2/'
echo
echo "Registro: deploy/$reporte"
[ "$fallas" -eq 0 ] || exit 1
