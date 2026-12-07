#!/bin/sh
# Prueba de `motor --salud`, el HEALTHCHECK de la imagen (MOT-11), con el
# binario real:
#   1. sin servidor en el puerto, sale con 1;
#   2. con el motor arriba, sale con 0;
#   3. con un argumento desconocido, sale con 2.
#
# Uso: salud.sh <motor> <puerto>
set -u
motor=$1
export ATED_PORT=$2
pid=

falla() {
  echo "FALLA: $1" >&2
  if [ -n "$pid" ]; then kill "$pid"; fi
  exit 1
}

"$motor" --salud
[ $? -eq 1 ] || falla "sin servidor, --salud debe salir con 1"

"$motor" > /dev/null &
pid=$!
intentos=0
until "$motor" --salud; do
  intentos=$((intentos + 1))
  [ "$intentos" -lt 50 ] || falla "con el motor arriba, --salud nunca salio con 0"
  sleep 0.1
done
kill "$pid"
wait "$pid"
pid=

"$motor" --otra 2> /dev/null
[ $? -eq 2 ] || falla "con un argumento desconocido debe salir con 2"

echo "motor --salud: 3 casos correctos"
