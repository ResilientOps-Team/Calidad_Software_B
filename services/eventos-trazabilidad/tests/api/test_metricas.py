"""EVT-18: `/metrics` en el formato del chasis; de ahí salen los SLIs de latencia y errores."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from api.metricas import LIMITES, Metricas


def _metricas(cliente: TestClient) -> str:
    r = cliente.get("/metrics")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/plain; version=0.0.4")
    return r.text


def test_expone_contador_e_histograma_con_las_tres_etiquetas(cliente: TestClient) -> None:
    cliente.get("/health")

    texto = _metricas(cliente)

    assert "# TYPE http_requests_total counter" in texto
    assert "# TYPE http_request_duration_seconds histogram" in texto
    assert (
        'http_requests_total{service="eventos-trazabilidad",route="/health",status="200"} 1'
        in texto
    )


def test_la_ruta_es_la_plantilla_y_no_la_url_real(cliente: TestClient) -> None:
    cliente.get("/api/v1/eventos/00000000-0000-0000-0000-000000000000")

    texto = _metricas(cliente)

    assert 'route="/api/v1/eventos/{evento_id}"' in texto
    assert "00000000-0000" not in texto


def test_cuenta_los_4xx_para_el_sli_de_errores(
    cliente: TestClient, cuerpo_aspirina: dict
) -> None:
    cliente.post("/api/v1/eventos", json=cuerpo_aspirina)
    cliente.post("/api/v1/eventos", json={"tipo": "x"})

    texto = _metricas(cliente)

    assert 'route="/api/v1/eventos",status="201"} 1' in texto
    assert 'route="/api/v1/eventos",status="422"} 1' in texto


def test_ruta_inexistente_usa_la_etiqueta_desconocida(cliente: TestClient) -> None:
    cliente.get("/no-existe")

    assert 'route="desconocida",status="404"} 1' in _metricas(cliente)


def test_histograma_incluye_los_limites_del_slo_de_300_ms_y_2_s() -> None:
    assert 0.3 in LIMITES
    assert 2.0 in LIMITES


def test_buckets_acumulados_y_sin_perder_peticiones() -> None:
    metricas = Metricas("eventos-trazabilidad")
    metricas.registrar("/x", 200, 0.02)
    metricas.registrar("/x", 200, 0.4)

    texto = metricas.exponer()

    assert re.search(r'le="0.025"\} 1\n', texto)
    assert re.search(r'le="0.3"\} 1\n', texto)
    assert re.search(r'le="0.5"\} 2\n', texto)
    assert re.search(r'le="\+Inf"\} 2\n', texto)
    assert re.search(r"_count\{[^}]*\} 2\n", texto)


def test_limites_invalidos(cliente: TestClient) -> None:
    with pytest.raises(ValueError):
        Metricas("x", limites=(1.0, 0.5))
