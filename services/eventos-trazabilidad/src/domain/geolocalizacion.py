"""Coordenadas → ubigeo.

Aproximación por el centroide de distrito más cercano. Cuando DAT-02 aporte los límites
distritales del INEI se podrá cambiar por un punto-en-polígono sin tocar el resto del
dominio (el enriquecedor depende del puerto `Geolocalizador`).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from math import asin, cos, radians, sin, sqrt

RADIO_TIERRA_KM = 6371.0

# Rectángulo que contiene al territorio peruano (con un pequeño margen).
_LAT_MIN, _LAT_MAX = -18.4, 0.1
_LON_MIN, _LON_MAX = -81.4, -68.6


@dataclass(frozen=True)
class Centroide:
    ubigeo: str
    lat: float
    lon: float


def distancia_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distancia de círculo máximo (fórmula de haversine)."""
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * RADIO_TIERRA_KM * asin(sqrt(a))


def dentro_del_peru(lat: float, lon: float) -> bool:
    return _LAT_MIN <= lat <= _LAT_MAX and _LON_MIN <= lon <= _LON_MAX


class GeolocalizadorPorCentroides:
    def __init__(self, centroides: Iterable[Centroide]) -> None:
        self._centroides = tuple(centroides)

    def ubigeo_de(self, lat: float, lon: float) -> str | None:
        if not self._centroides or not dentro_del_peru(lat, lon):
            return None
        mas_cercano = min(self._centroides, key=lambda c: distancia_km(lat, lon, c.lat, c.lon))
        return mas_cercano.ubigeo
