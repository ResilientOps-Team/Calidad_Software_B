"""EVT-06: coordenadas → ubigeo por el centroide de distrito más cercano."""

from __future__ import annotations

import pytest

from domain.geolocalizacion import Centroide, GeolocalizadorPorCentroides, distancia_km

CENTROIDES = [
    Centroide("210101", -15.8402, -70.0219),  # Puno
    Centroide("211101", -15.4997, -70.1333),  # Juliaca
    Centroide("150122", -12.1211, -77.0297),  # Miraflores
]


def test_distancia_haversine_lima_puno() -> None:
    # Lima (Miraflores) → Puno ≈ 860 km en línea recta.
    assert distancia_km(-12.1211, -77.0297, -15.8402, -70.0219) == pytest.approx(860, abs=10)


@pytest.mark.parametrize(
    ("lat", "lon", "ubigeo"),
    [
        (-15.8402, -70.0219, "210101"),  # plaza de Puno
        (-15.83, -70.03, "210101"),  # cerca de Puno
        (-15.52, -70.12, "211101"),  # cerca de Juliaca
        (-12.10, -77.04, "150122"),  # Lima
    ],
)
def test_asigna_el_ubigeo_del_centroide_mas_cercano(lat: float, lon: float, ubigeo: str) -> None:
    assert GeolocalizadorPorCentroides(CENTROIDES).ubigeo_de(lat, lon) == ubigeo


@pytest.mark.parametrize(
    ("lat", "lon"),
    [
        (-34.60, -58.38),  # Buenos Aires
        (0.0, 0.0),
        (4.71, -74.07),  # Bogotá
    ],
)
def test_fuera_del_peru_no_asigna_ubigeo(lat: float, lon: float) -> None:
    assert GeolocalizadorPorCentroides(CENTROIDES).ubigeo_de(lat, lon) is None


def test_sin_centroides_no_asigna_ubigeo() -> None:
    assert GeolocalizadorPorCentroides([]).ubigeo_de(-15.84, -70.02) is None
