"""Catálogo semilla del INEI usado por la app hasta que DAT-02 aporte el catálogo completo."""

from __future__ import annotations

from domain.ubigeo import CodigoUbigeo
from infrastructure.catalogo_inei import CENTROIDES, crear_catalogo, crear_geolocalizador


def test_incluye_los_25_departamentos() -> None:
    departamentos = {CodigoUbigeo(c.ubigeo).departamento for c in CENTROIDES}

    assert len(departamentos) == 25


def test_cada_centroide_se_resuelve_en_el_catalogo() -> None:
    catalogo = crear_catalogo()

    for centroide in CENTROIDES:
        catalogo.resolver(centroide.ubigeo)  # no lanza UbigeoDesconocido


def test_coordenadas_de_juliaca_se_ubican_en_san_roman() -> None:
    ubigeo = crear_geolocalizador().ubigeo_de(-15.4997, -70.1333)

    assert ubigeo is not None
    assert crear_catalogo().resolver(ubigeo).provincia == "SAN ROMAN"
