#!/usr/bin/env bash
# Criterio de aceptación de PLT-14: al apagar un nodo, SELECT e INSERT siguen funcionando.
# Uso (desde deploy/, con `docker compose up -d` ya levantado):
#   ./scripts/probar-caida-nodo.sh              # apaga nodo-centro
#   ./scripts/probar-caida-nodo.sh nodo-sur     # apaga otro nodo
# Al terminar vuelve a encender el nodo. Sale con código 1 si alguna operación falla.

set -u
cd "$(dirname "$0")/.."

victima="${1:-nodo-centro}"
case "$victima" in
  nodo-norte|nodo-centro|nodo-sur) ;;
  *) echo "Nodo desconocido: $victima (usa nodo-norte, nodo-centro o nodo-sur)"; exit 2 ;;
esac

# El cliente SQL corre dentro de un nodo que sigue vivo y entra por HAProxy, como los servicios.
for nodo in nodo-norte nodo-sur nodo-centro; do
  [ "$nodo" != "$victima" ] && cliente="$nodo" && break
done

sql() {
  docker exec "$cliente" cockroach sql --insecure --host=haproxy:26257 --format=tsv -e "$1"
}

# Como haría un servicio: reintenta los errores transitorios de CockroachDB (40001, 40003,
# conexión) mientras el cluster mueve los leases del nodo caído. Máximo REINTENTO_S segundos.
REINTENTO_S="${REINTENTO_S:-30}"
sql_con_reintento() {
  local inicio=$SECONDS intentos=0
  while :; do
    intentos=$((intentos + 1))
    if salida=$(sql "$1" 2>&1); then
      printf '%s\n' "$salida"
      [ "$intentos" -gt 1 ] && echo "(${intentos} intentos, $((SECONDS - inicio)) s)" >&2
      return 0
    fi
    if [ $((SECONDS - inicio)) -ge "$REINTENTO_S" ]; then
      printf '%s\n' "$salida" >&2
      return 1
    fi
    sleep 1
  done
}

contar() {
  sql_con_reintento "SELECT count(*) FROM plataforma.latidos;" 2>/dev/null | tail -n 1
}

fallas=0
paso() {
  local nombre="$1"; shift
  if "$@" > /tmp/ated-paso.log 2>&1; then
    printf '  OK     %s %s\n' "$nombre" "$(grep -o '([0-9]* intentos, [0-9]* s)' /tmp/ated-paso.log | tail -n 1)"
  else
    printf '  FALLA  %s\n' "$nombre"
    sed 's/^/         /' /tmp/ated-paso.log | tail -n 5
    fallas=$((fallas + 1))
  fi
}

restaurar() {
  docker start "$victima" > /dev/null 2>&1 || true
}
trap restaurar EXIT

echo "Antes de la caída (3 nodos)"
paso "INSERT" sql_con_reintento "INSERT INTO plataforma.latidos (origen) VALUES ('antes');"
antes=$(contar)
paso "SELECT (filas: ${antes:-?})" test -n "$antes"

echo "Apagando $victima..."
docker stop "$victima" > /dev/null
inicio=$SECONDS

echo "Con $victima caído (2 de 3 nodos)"
paso "INSERT" sql_con_reintento "INSERT INTO plataforma.latidos (origen) VALUES ('durante');"
despues=$(contar)
paso "SELECT (filas: ${despues:-?})" test -n "$despues"
paso "La fila nueva está" test "${despues:-0}" -gt "${antes:-0}"
paso "Lectura de una base de servicio" sql_con_reintento "SELECT count(*) FROM [SHOW TABLES FROM padron];"
echo "  Tiempo con el nodo caído: $((SECONDS - inicio)) s"

echo "Encendiendo $victima..."
docker start "$victima" > /dev/null
trap - EXIT

echo
if [ "$fallas" -eq 0 ]; then
  echo "SELECT e INSERT siguieron funcionando con $victima caído."
else
  echo "$fallas operación(es) fallaron con $victima caído."
  exit 1
fi
