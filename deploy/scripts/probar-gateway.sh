#!/usr/bin/env bash
# Criterio de aceptación de PLT-15: sin token, las APIs no públicas responden 401.
# Uso (desde deploy/, con `docker compose up -d` ya levantado): ./scripts/probar-gateway.sh
# Sale con código 1 si alguna comprobación falla.

set -u
GW="${ATED_GATEWAY_URL:-http://localhost:8080}"
fallas=0

codigo() { curl -s -o /dev/null -w '%{http_code}' --max-time 5 "$@"; }

esperar() {
  local nombre="$1" esperado="$2" obtenido="$3"
  if [[ "$obtenido" =~ ^($esperado)$ ]]; then
    printf '  OK     %-52s %s\n' "$nombre" "$obtenido"
  else
    printf '  FALLA  %-52s %s (se esperaba %s)\n' "$nombre" "$obtenido" "$esperado"
    fallas=$((fallas + 1))
  fi
}

echo "Rutas públicas"
esperar "GET /ping" 200 "$(codigo "$GW/ping")"

echo "Sin token → 401"
for ruta in /api/v1/eventos /api/v1/indicadores "/api/v1/ciudadanos?dni=12345678" \
            /api/v1/productores /api/v1/campanas /api/v1/ruta-que-no-existe; do
  esperar "GET $ruta" 401 "$(codigo "$GW$ruta")"
done
esperar "POST /api/v1/eventos" 401 "$(codigo -X POST -H 'Content-Type: application/json' -d '{}' "$GW/api/v1/eventos")"
esperar "Token inventado" 401 "$(codigo -H 'Authorization: Bearer a.b.c' "$GW/api/v1/eventos")"

echo "Con token de desarrollo"
respuesta=$(curl -s --max-time 5 -X POST "$GW/auth/token" -H 'Content-Type: application/json' \
  -d '{"usuario": "prueba", "rol": "funcionario"}')
token=$(printf '%s' "$respuesta" | sed -n 's/.*"access_token": *"\([^"]*\)".*/\1/p')
esperar "POST /auth/token entrega un token" 1 "$([ -n "$token" ] && echo 1 || echo 0)"
auth=(-H "Authorization: Bearer $token")
# Con token el gateway deja pasar: responde el servicio (2xx/4xx) o 502/503 si aún no está levantado.
esperar "GET /api/v1/eventos ya no da 401" '2..|4[02-9].|5..' "$(codigo "${auth[@]}" "$GW/api/v1/eventos/no-existe")"
esperar "GET /api/v1/ruta-que-no-existe da 404" 404 "$(codigo "${auth[@]}" "$GW/api/v1/ruta-que-no-existe")"
esperar "Rol inválido en /auth/token da 400" 400 \
  "$(codigo -X POST "$GW/auth/token" -H 'Content-Type: application/json' -d '{"usuario":"x","rol":"admin"}')"

echo
if [ "$fallas" -eq 0 ]; then
  echo "El gateway exige token en todas las APIs no públicas."
else
  echo "$fallas comprobación(es) fallaron."
  exit 1
fi
