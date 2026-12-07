"""EVT-18: `/metrics` en el formato del chasis; de ahí salen los SLIs de latencia y errores."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from api.metricas import LIMITES, Metricas
from infrastructure.sli import ENTREGA_LIMITES, SliEntrega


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
        'http_requests_total{service="notificaciones",route="/health",status="200"} 1'
        in texto
    )


def test_la_ruta_es_la_plantilla_y_no_la_url_real(cliente: TestClient) -> None:
    cliente.get("/api/v1/campanas/00000000-0000-0000-0000-000000000000")

    texto = _metricas(cliente)

    assert 'route="/api/v1/campanas/{campana_id}"' in texto
    assert "00000000-0000" not in texto


def test_cuenta_los_2xx_y_4xx_para_el_sli_de_errores(
    cliente: TestClient, cuerpo_fresas: dict
) -> None:
    cliente.post("/api/v1/campanas", json=cuerpo_fresas)
    cliente.post("/api/v1/campanas", json={"nombre": ""})

    texto = _metricas(cliente)

    assert 'route="/api/v1/campanas",status="201"} 1' in texto
    assert 'route="/api/v1/campanas",status="422"} 1' in texto


def test_expone_la_profundidad_de_la_cola_y_de_la_dlq(
    cliente: TestClient, cuerpo_fresas: dict
) -> None:
    cliente.post("/api/v1/campanas", json=cuerpo_fresas)

    texto = _metricas(cliente)

    cola = 'service="notificaciones",cola="notificaciones.envio"'
    assert "# TYPE notificaciones_cola_profundidad gauge" in texto
    assert f"notificaciones_cola_profundidad{{{cola}}} 100" in texto
    assert f"notificaciones_cola_dlq_profundidad{{{cola}}} 0" in texto


def test_ruta_inexistente_usa_la_etiqueta_desconocida(cliente: TestClient) -> None:
    cliente.get("/no-existe")

    assert 'route="desconocida",status="404"} 1' in _metricas(cliente)


def test_histograma_incluye_los_limites_del_slo_de_300_ms_y_2_s() -> None:
    assert 0.3 in LIMITES
    assert 2.0 in LIMITES


def test_buckets_acumulados_y_sin_perder_peticiones() -> None:
    metricas = Metricas("notificaciones")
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


def test_la_entrega_en_menos_de_60_s_tiene_su_bucket_para_el_slo() -> None:
    assert 60.0 in ENTREGA_LIMITES


def test_sli_de_entrega_cuenta_por_resultado_y_acumula_buckets() -> None:
    sli = SliEntrega("notificaciones")
    sli.registrar(2.0, enviado=True)
    sli.registrar(75.0, enviado=True)
    sli.registrar(1.0, enviado=False)

    texto = sli.exponer({}, {})

    base = 'notificaciones_entrega_segundos'
    envio = 'service="notificaciones",resultado="enviado"'
    assert f"# TYPE {base} histogram" in texto
    assert f'{base}_bucket{{{envio},le="60.0"}} 1' in texto
    assert f'{base}_bucket{{{envio},le="+Inf"}} 2' in texto
    assert f'{base}_count{{service="notificaciones",resultado="fallido"}} 1' in texto
    assert f"{base}_sum{{{envio}}} 77.0" in texto


def test_sli_de_entrega_ignora_tiempos_negativos() -> None:
    sli = SliEntrega("notificaciones")
    sli.registrar(-3.0, enviado=True)

    assert 'resultado="enviado",le="1.0"} 1' in sli.exponer({}, {})
