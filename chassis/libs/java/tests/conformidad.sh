#!/bin/sh
# Prueba de conformidad del chasis (chassis/tests, PLT-11) contra el servicio de ejemplo de la
# librería Java (src/test/.../ServidorEjemplo), con sus logs.
#
# Uso, desde chassis/libs/java:
#   sh tests/conformidad.sh [puerto] [python 3.12+]
# Requiere Maven (o ./mvnw) y Java 21+. La prueba de conformidad usa solo la biblioteca estándar.
set -eu
puerto=${1:-8097}
python=${2:-python3}
raiz=$(cd "$(dirname "$0")/.." && pwd)
fuentes=$(cd "$raiz/../../tests/src" && pwd)
cd "$raiz"

MVN=mvn
if [ -x ./mvnw ]; then MVN=./mvnw; fi

# Compila y arma el classpath de pruebas (el servicio de ejemplo vive en src/test).
$MVN -B -ntp -q test-compile dependency:build-classpath \
  -Dmdep.outputFile=target/classpath.txt -Dmdep.includeScope=test

# En Windows (Git Bash) el separador del classpath es ";".
separador=:
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) separador=';' ;; esac
classpath="target/classes${separador}target/test-classes${separador}$(cat target/classpath.txt)"

logs=$(mktemp)
ATED_PORT=$puerto ATED_SERVICE_NAME=chasis-java-ejemplo ATED_NODO=prueba ATED_SERVICE_VERSION=0.1.0 \
  java -cp "$classpath" pe.ated.chasis.prueba.ServidorEjemplo > "$logs" 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -f "$logs"' EXIT

export PYTHONPATH="$fuentes"
"$python" - "$puerto" <<'EOF'
import sys, time, urllib.request
url = f"http://127.0.0.1:{sys.argv[1]}/health"
for _ in range(240):  # hasta 60 s
    try:
        urllib.request.urlopen(url, timeout=1)
        sys.exit(0)
    except OSError:
        time.sleep(0.25)
sys.exit("el servidor de ejemplo no respondio en 60 s")
EOF

"$python" -m conformidad "http://127.0.0.1:$puerto" --logs "$logs"
