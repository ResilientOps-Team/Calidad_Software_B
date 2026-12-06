from __future__ import annotations

import logging
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

from ated_chasis import Config, IdentidadServicio

RAIZ_REPO = Path(__file__).resolve().parents[4]
# La prueba de conformidad del chasis (PLT-11) valida la salida de la librería.
sys.path.insert(0, str(RAIZ_REPO / "chassis" / "tests" / "src"))

SECRETO = "secreto-de-prueba"
TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"
TRACEPARENT = f"00-{TRACE}-00f067aa0ba902b7-01"


@pytest.fixture
def identidad() -> IdentidadServicio:
    return IdentidadServicio(servicio="servicio-prueba", version="1.2.3", nodo="sur")


@pytest.fixture
def config(identidad: IdentidadServicio) -> Config:
    return Config(identidad=identidad, puerto=8000, jwt_secreto=SECRETO, jwt_emisor="ated-dev")


@pytest.fixture(autouse=True)
def restaurar_logging() -> Iterator[None]:
    """`configurar_logs` cambia el logger raíz del proceso: se restaura tras cada prueba."""
    raiz = logging.getLogger()
    manejadores, nivel = raiz.handlers[:], raiz.level
    acceso = logging.getLogger("uvicorn.access")
    yield
    raiz.handlers[:] = manejadores
    raiz.setLevel(nivel)
    acceso.disabled = False
