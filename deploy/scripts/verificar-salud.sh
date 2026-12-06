#!/usr/bin/env bash
# Verifica que todo lo levantado con docker compose responda (criterio de aceptación de PLT-13).
# Uso (desde deploy/):  ./scripts/verificar-salud.sh
# Sale con código 1 si algo no responde 200.

set -u
cd "$(dirname "$0")/.."

fallas=0

revisar() {
  local nombre="$1" url="$2" codigo
  codigo=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$url")
  if [ "$codigo" = "200" ]; then
    printf '  OK    %-24s %s\n' "$nombre" "$url"
  else
    printf '  FALLA %-24s %s (HTTP %s)\n' "$nombre" "$url" "${codigo:-sin respuesta}"
    fallas=$((fallas + 1))
  fi
}

echo "Infraestructura"
revisar "gateway"               "http://localhost:8080/ping"
revisar "haproxy"               "http://localhost:8404/"
revisar "cockroachdb (cluster)" "http://localhost:8088/health?ready=1"
revisar "rabbitmq"              "http://localhost:15672/"
revisar "mailpit"               "http://localhost:8025/"
revisar "prometheus"            "http://localhost:9090/-/ready"
revisar "grafana"               "http://localhost:3000/api/health"
revisar "loki"                  "http://localhost:3100/ready"

echo "Nodos de la base de datos"
for nodo in nodo-norte nodo-centro nodo-sur; do
  estado=$(docker inspect -f '{{.State.Status}}{{if .State.Health}}/{{.State.Health.Status}}{{end}}' \
    "$nodo" 2>/dev/null || true)
  printf '  %-18s %s\n' "${estado:-no existe}" "$nodo"
done

echo "Componentes levantados"
corriendo=$(docker compose ps --services --status running 2>/dev/null)
hay_componentes=0
for par in padron-ciudadano:8081 motor-coincidencias:8082 eventos-trazabilidad:8083 \
           notificaciones:8084 app-tablero:8090; do
  servicio="${par%%:*}"
  puerto="${par##*:}"
  if printf '%s\n' "$corriendo" | grep -qx "$servicio"; then
    hay_componentes=1
    revisar "$servicio" "http://localhost:${puerto}/health"
  fi
done
[ "$hay_componentes" = "0" ] && echo "  (ninguno: aún no tienen Dockerfile o están detrás de su perfil)"

echo
if [ "$fallas" -eq 0 ]; then
  echo "Todo responde 200."
else
  echo "$fallas verificación(es) fallaron."
  exit 1
fi
