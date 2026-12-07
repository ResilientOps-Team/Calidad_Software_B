#!/usr/bin/env bash
# Decide qué quality gates corren en un PR o push (PLT-19, quality-gates.yml).
#
# El motor, eventos y notificaciones tienen sus propios workflows; aquí solo entran en la
# conformidad. Un gate corre si su componente cambió y ya tiene proyecto (pom.xml, pyproject.toml,
# pubspec.yaml, CMakeLists.txt o Dockerfile). Si cambian el propio workflow o este script, o no hay base
# con la que comparar, corren todos los gates de los componentes que ya tienen proyecto.
#
# Entrada (variables de entorno):
#   EVENTO       pull_request | push | otro
#   BASE_PR      SHA base del PR
#   ANTES_PUSH   SHA anterior del push
#   ARCHIVOS_CAMBIADOS  (opcional, para pruebas) lista de archivos, uno por línea; evita git diff
# Salida: líneas clave=valor en $GITHUB_OUTPUT (o en stdout si no está definido).
set -euo pipefail

raiz="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
cd "$raiz"
salida="${GITHUB_OUTPUT:-/dev/stdout}"
servicios_conformidad="chassis/build-logic/ci/conformidad-servicios.json"

todo=false
if [ -n "${ARCHIVOS_CAMBIADOS+x}" ]; then
  cambios="$ARCHIVOS_CAMBIADOS"
else
  case "${EVENTO:-}" in
    pull_request) base="${BASE_PR:-}" ;;
    push) base="${ANTES_PUSH:-}" ;;
    *) base="" ;;
  esac
  if [ -z "$base" ] || ! git cat-file -e "$base^{commit}" 2>/dev/null; then
    echo "Sin base comparable: se ejecutan todos los gates."
    todo=true
    cambios=""
  else
    cambios="$(git diff --name-only "$base...HEAD")"
  fi
fi

echo "Archivos cambiados:"
echo "${cambios:-(ninguno)}"

if printf '%s\n' "$cambios" | grep -qE '^(\.github/workflows/quality-gates\.yml|chassis/build-logic/ci/detectar-cambios\.sh)$'; then
  echo "Cambió la definición de los quality gates: se ejecutan todos."
  todo=true
fi

cambio() {
  [ "$todo" = true ] || printf '%s\n' "$cambios" | grep -qE "$1"
}

# gate <salida> <regex de rutas> <archivo de proyecto>
gate() {
  local valor=false
  if [ -f "$3" ] && cambio "$2"; then
    valor=true
  fi
  echo "$1=$valor" >> "$salida"
  echo "  $1: $valor"
}

echo "Gates:"
gate padron '^(services/padron-ciudadano/|\.github/workflows/reutilizable-java\.yml$)' \
  services/padron-ciudadano/pom.xml
gate tablero '^(services/app-tablero/|\.github/workflows/reutilizable-flutter\.yml$)' \
  services/app-tablero/pubspec.yaml
# Las pruebas de la librería Python corren la prueba de conformidad contra su ejemplo.
gate chasis-python '^(chassis/libs/python/|chassis/tests/|\.github/workflows/reutilizable-python\.yml$)' \
  chassis/libs/python/pyproject.toml
# La librería C++ también corre la conformidad contra su servidor de ejemplo.
gate chasis-cpp '^(chassis/libs/cpp/|chassis/tests/|\.github/workflows/reutilizable-cpp\.yml$)' \
  chassis/libs/cpp/CMakeLists.txt
gate herramienta-conformidad '^(chassis/tests/|\.github/workflows/reutilizable-python\.yml$)' \
  chassis/tests/pyproject.toml

# Conformidad: los servicios de conformidad-servicios.json con Dockerfile cuyo código, la
# herramienta de conformidad o la propia lista cambiaron.
seleccion="$(TODO="$todo" CAMBIOS="$cambios" LISTA="$servicios_conformidad" python3 - <<'PY'
import json, os
todo = os.environ["TODO"] == "true"
cambios = [c for c in os.environ["CAMBIOS"].splitlines() if c]
lista = os.environ["LISTA"]
with open(lista, encoding="utf-8") as f:
    servicios = json.load(f)
comunes = ("chassis/tests/",)
seleccion = []
for s in servicios:
    carpeta = f"services/{s['servicio']}/"
    if not os.path.isfile(carpeta + "Dockerfile"):
        continue
    if todo or any(c.startswith((carpeta, *comunes)) or c == lista for c in cambios):
        seleccion.append(s)
print(json.dumps(seleccion, separators=(",", ":")))
PY
)"
echo "conformidad=$seleccion" >> "$salida"
echo "  conformidad: $seleccion"
