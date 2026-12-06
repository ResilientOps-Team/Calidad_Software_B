#!/bin/sh
# Prueba de conformidad del chasis (chassis/tests, PLT-11) contra el servidor de
# ejemplo, con sus logs. Despues lo apaga con SIGTERM y revisa tambien las
# lineas del apagado.
#
# Uso: conformidad.sh <servidor> <python 3.12+> <chassis/tests/src> <puerto>
set -eu
servidor=$1
python=$2
fuentes=$3
puerto=$4

logs=$(mktemp)
ATED_PORT=$puerto ATED_NODO=prueba "$servidor" > "$logs" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -f "$logs"' EXIT

export PYTHONPATH="$fuentes"
"$python" - "$puerto" <<'EOF'
import sys, time, urllib.request
url = f"http://127.0.0.1:{sys.argv[1]}/health"
for _ in range(100):  # hasta 5 s
    try:
        urllib.request.urlopen(url, timeout=1)
        sys.exit(0)
    except OSError:
        time.sleep(0.05)
sys.exit("el servidor de ejemplo no respondio en 5 s")
EOF

"$python" -m conformidad "http://127.0.0.1:$puerto" --logs "$logs"

kill -TERM "$pid"
wait "$pid"  # con set -e, falla si el servidor no termina con 0
"$python" - "$logs" <<'EOF'
import sys
from conformidad.verificaciones import verificar_logs
with open(sys.argv[1], encoding="utf-8") as archivo:
    resultado = verificar_logs(archivo.read().splitlines())
print(f"  [{'OK' if resultado.ok else 'FALLA'}] logs tras el apagado: {resultado.detalle}")
sys.exit(0 if resultado.ok else 1)
EOF
