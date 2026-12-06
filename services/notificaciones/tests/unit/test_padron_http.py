from __future__ import annotations

import httpx
import pytest

from domain.campana import CriteriosSegmentacion
from domain.errores import PadronNoDisponible
from infrastructure.circuit_breaker import CircuitBreaker
from infrastructure.padron_http import ClientePadronHttp

ITEM = {"id": "P1", "cultivo": "fresa", "region": "PUNO", "correo": "a@ated.test"}


def _cliente(handler, *, reintentos: int = 3, umbral: int = 5):
    esperas: list[float] = []
    cliente = ClientePadronHttp(
        "http://padron",
        transport=httpx.MockTransport(handler),
        reintentos=reintentos,
        breaker=CircuitBreaker(umbral=umbral),
        dormir=esperas.append,
    )
    return cliente, esperas


def test_lista_productores_con_filtros_y_paginacion() -> None:
    vistas: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        vistas.append(req)
        return httpx.Response(200, json={"items": [ITEM]})

    cliente, _ = _cliente(handler)

    productores = cliente.listar_productores(
        cultivo="fresa", regiones=("PUNO", "CUSCO"), pagina=2, tamano=50
    )

    assert [p.id for p in productores] == ["P1"]
    url = vistas[0].url
    assert url.path == "/productores"
    assert url.params["cultivo"] == "fresa"
    assert url.params["region"] == "PUNO,CUSCO"
    assert url.params["pagina"] == "2"
    assert url.params["tamano"] == "50"


def test_reintenta_5xx_transitorio_con_backoff() -> None:
    respuestas = iter([503, 502, 200])

    def handler(_: httpx.Request) -> httpx.Response:
        codigo = next(respuestas)
        return httpx.Response(codigo, json={"items": [ITEM]})

    cliente, esperas = _cliente(handler)

    assert len(cliente.listar_productores(cultivo="fresa", regiones=None, pagina=1, tamano=10)) == 1
    assert len(esperas) == 2
    assert esperas[1] > esperas[0]


def test_respeta_retry_after() -> None:
    respuestas = iter([429, 200])

    def handler(_: httpx.Request) -> httpx.Response:
        if next(respuestas) == 429:
            return httpx.Response(503, headers={"Retry-After": "2"})
        return httpx.Response(200, json={"items": []})

    cliente, esperas = _cliente(handler)
    cliente.listar_productores(cultivo="fresa", regiones=None, pagina=1, tamano=10)

    assert esperas == [2.0]


def test_no_reintenta_4xx() -> None:
    llamadas = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal llamadas
        llamadas += 1
        return httpx.Response(400)

    cliente, _ = _cliente(handler)

    with pytest.raises(PadronNoDisponible):
        cliente.listar_productores(cultivo="fresa", regiones=None, pagina=1, tamano=10)
    assert llamadas == 1


def test_padron_caido_agota_reintentos_y_lanza_padron_no_disponible() -> None:
    llamadas = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal llamadas
        llamadas += 1
        raise httpx.ConnectError("caído")

    cliente, _ = _cliente(handler, reintentos=3)

    with pytest.raises(PadronNoDisponible):
        cliente.listar_productores(cultivo="fresa", regiones=None, pagina=1, tamano=10)
    assert llamadas == 4  # 1 intento + 3 reintentos


def test_el_circuito_abierto_falla_rapido_sin_llamar() -> None:
    llamadas = 0

    def handler(_: httpx.Request) -> httpx.Response:
        nonlocal llamadas
        llamadas += 1
        raise httpx.ConnectError("caído")

    cliente, _ = _cliente(handler, reintentos=0, umbral=2)
    for _ in range(2):
        with pytest.raises(PadronNoDisponible):
            cliente.listar_productores(cultivo="fresa", regiones=None, pagina=1, tamano=10)
    antes = llamadas

    with pytest.raises(PadronNoDisponible):
        cliente.listar_productores(cultivo="fresa", regiones=None, pagina=1, tamano=10)

    assert llamadas == antes


def test_contar_productores_usa_el_total() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"items": [ITEM], "total": 300000})

    cliente, _ = _cliente(handler)

    assert cliente.contar_productores(CriteriosSegmentacion("fresa", ("PUNO",))) == 300000
