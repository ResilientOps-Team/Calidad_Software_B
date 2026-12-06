"""RNF-EVT-02 (EVT-01): humo de latencia, p95 ≤ 300 ms.

Mide en proceso (sin red ni BD), así que solo detecta regresiones groseras del código del
servicio. La medición real bajo carga es la de Locust (EVT-17).
"""

from __future__ import annotations

from collections.abc import Callable
from statistics import quantiles
from time import perf_counter

import pytest
from fastapi.testclient import TestClient

P95_MAXIMO_MS = 300.0
PETICIONES = 200


def _p95_ms(peticion: Callable[[], int]) -> float:
    duraciones = []
    for _ in range(PETICIONES):
        inicio = perf_counter()
        assert peticion() < 400
        duraciones.append((perf_counter() - inicio) * 1000)
    return quantiles(duraciones, n=100)[94]


@pytest.mark.rendimiento
def test_p95_de_registrar_evento(cliente: TestClient, cuerpo_aspirina: dict) -> None:
    p95 = _p95_ms(lambda: cliente.post("/api/v1/eventos", json=cuerpo_aspirina).status_code)

    assert p95 <= P95_MAXIMO_MS


@pytest.mark.rendimiento
def test_p95_de_indicadores_con_eventos_registrados(
    cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    for _ in range(PETICIONES):
        cliente.post("/api/v1/eventos", json=cuerpo_aspirina)

    p95 = _p95_ms(lambda: cliente.get("/api/v1/indicadores?nivel=distrito").status_code)

    assert p95 <= P95_MAXIMO_MS
