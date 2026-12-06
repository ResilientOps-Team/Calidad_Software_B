#!/usr/bin/env bash
# Ejecuta la suite E2E (PLT-16) contra el compose ya levantado.
# Uso: bash e2e/correr.sh [argumentos de behave]
#   bash e2e/correr.sh                  # toda la suite
#   bash e2e/correr.sh --tags=@cu-04    # un caso de uso
# Variables: ATED_E2E_URL (gateway, por defecto http://localhost:8080), ATED_E2E_ESPERA (s).

set -euo pipefail
cd "$(dirname "$0")"

python_cmd=$(command -v python3 || command -v python)
if [ ! -d .venv ]; then
  "$python_cmd" -m venv .venv
fi
# Linux/macOS usan bin/; Windows (Git Bash) usa Scripts/.
if [ -x .venv/bin/python ]; then py=.venv/bin/python; else py=.venv/Scripts/python; fi
"$py" -m pip install --quiet --disable-pip-version-check -r requirements.txt

exec "$py" -m behave "$@"
