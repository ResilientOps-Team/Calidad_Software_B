"""EVT-18: el worker corre en su propio proceso y expone sus SLIs en `/metrics`."""

from __future__ import annotations

import urllib.error
import urllib.request
from collections.abc import Iterator

import pytest

from infrastructure.servidor_metricas import ServidorMetricas
from infrastructure.sli import SliEntrega


@pytest.fixture
def servidor() -> Iterator[tuple[ServidorMetricas, SliEntrega]]:
    sli = SliEntrega("notificaciones")
    servidor = ServidorMetricas(sli, puerto=0)  # puerto 0: el sistema elige uno libre
    servidor.iniciar()
    yield servidor, sli
    servidor.detener()


def _get(servidor: ServidorMetricas, ruta: str):
    return urllib.request.urlopen(f"http://127.0.0.1:{servidor.puerto}{ruta}", timeout=2)


def test_metrics_expone_el_histograma_de_entrega(servidor) -> None:
    srv, sli = servidor
    sli.registrar(3.0, enviado=True)

    respuesta = _get(srv, "/metrics")
    texto = respuesta.read().decode()

    assert respuesta.status == 200
    assert respuesta.headers["Content-Type"].startswith("text/plain; version=0.0.4")
    etiquetas = 'service="notificaciones",resultado="enviado"'
    assert f"notificaciones_entrega_segundos_count{{{etiquetas}}} 1" in texto


def test_refleja_las_entregas_registradas_despues_de_arrancar(servidor) -> None:
    srv, sli = servidor
    sli.registrar(1.0, enviado=True)
    sli.registrar(2.0, enviado=True)

    assert 'resultado="enviado"} 2' in _get(srv, "/metrics").read().decode()


def test_otras_rutas_devuelven_404(servidor) -> None:
    srv, _ = servidor

    with pytest.raises(urllib.error.HTTPError) as error:
        _get(srv, "/otra")

    assert error.value.code == 404


def test_detener_libera_el_puerto() -> None:
    servidor = ServidorMetricas(SliEntrega("notificaciones"), puerto=0)
    servidor.iniciar()
    puerto = servidor.puerto
    servidor.detener()

    with pytest.raises(urllib.error.URLError):
        urllib.request.urlopen(f"http://127.0.0.1:{puerto}/metrics", timeout=1)
