"""Criterio de aceptación de EVT-05: el servidor de ejemplo pasa la prueba de conformidad PLT-11.

Levanta `ejemplo/servidor.py` con uvicorn de verdad, en un puerto libre, y le corre
`python -m conformidad` con sus logs. En Linux y macOS además lo apaga con SIGTERM y revisa que
el apagado sea ordenado ("servicio detenido") y que esas líneas también cumplan el estándar.
"""

from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from conformidad.cli import main as conformidad
from conformidad.verificaciones import verificar_logs

from ated_chasis import emitir_jwt

RAIZ = Path(__file__).resolve().parents[1]
SECRETO = "secreto-de-conformidad"


def puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def esperar(url: str, segundos: float = 15) -> None:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        try:
            urllib.request.urlopen(url, timeout=1)
            return
        except OSError:
            time.sleep(0.1)
    raise AssertionError(f"el servidor de ejemplo no respondió en {segundos} s")


def estado(url: str, cabeceras: dict[str, str] | None = None) -> int:
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=cabeceras or {}),
                                    timeout=5) as r:
            return int(r.status)
    except urllib.error.HTTPError as error:
        return int(error.code)


@pytest.mark.conformidad
def test_servidor_de_ejemplo_pasa_la_conformidad(tmp_path: Path) -> None:
    puerto = puerto_libre()
    url = f"http://127.0.0.1:{puerto}"
    logs = tmp_path / "servidor.log"
    entorno = {
        **os.environ,
        "ATED_PORT": str(puerto),
        "ATED_NODO": "prueba",
        "ATED_JWT_SECRET": SECRETO,
        "PYTHONPATH": str(RAIZ / "src"),
    }
    with logs.open("w", encoding="utf-8") as salida:
        servidor = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "servidor:app", "--app-dir", str(RAIZ / "ejemplo"),
             "--host", "127.0.0.1", "--port", str(puerto)],
            stdout=salida, stderr=subprocess.STDOUT, env=entorno,
        )
    try:
        esperar(f"{url}/health")

        assert conformidad([url, "--logs", str(logs)]) == 0

        # La validación de JWT, de punta a punta.
        operador = {"Authorization": f"Bearer {emitir_jwt('ana', 'operador', SECRETO)}"}
        assert estado(f"{url}/api/v1/saludo") == 401
        assert estado(f"{url}/api/v1/saludo", operador) == 200
    finally:
        if sys.platform == "win32":  # Windows no tiene SIGTERM: el proceso termina sin apagado
            servidor.terminate()
            servidor.wait(timeout=10)
        else:
            servidor.send_signal(signal.SIGTERM)
            # uvicorn >= 0.29 vuelve a lanzar la señal tras el apagado ordenado: sale con -15.
            assert servidor.wait(timeout=10) in (0, -signal.SIGTERM)

    lineas = logs.read_text(encoding="utf-8").splitlines()
    assert verificar_logs(lineas).ok, lineas
    if sys.platform != "win32":
        assert "servicio detenido" in [json.loads(x)["message"] for x in lineas]
