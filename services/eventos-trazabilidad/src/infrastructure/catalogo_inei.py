"""Catálogo semilla de ubigeos del INEI.

Contiene la capital de cada departamento y algunos distritos usados en las pruebas, con las
coordenadas aproximadas de su plaza principal. TODO(DAT-02): reemplazar por el catálogo
completo de `data/ubigeo/` (1 874 distritos) con su fuente y licencia documentadas.
"""

from __future__ import annotations

from domain.geolocalizacion import Centroide, GeolocalizadorPorCentroides
from domain.ubigeo import CatalogoUbigeo, CodigoUbigeo

# (ubigeo, departamento, provincia, distrito, lat, lon)
_DISTRITOS: tuple[tuple[str, str, str, str, float, float], ...] = (
    ("010101", "AMAZONAS", "CHACHAPOYAS", "CHACHAPOYAS", -6.2317, -77.8690),
    ("020101", "ANCASH", "HUARAZ", "HUARAZ", -9.5278, -77.5278),
    ("030101", "APURIMAC", "ABANCAY", "ABANCAY", -13.6339, -72.8814),
    ("040101", "AREQUIPA", "AREQUIPA", "AREQUIPA", -16.3989, -71.5350),
    ("050101", "AYACUCHO", "HUAMANGA", "AYACUCHO", -13.1588, -74.2239),
    ("060101", "CAJAMARCA", "CAJAMARCA", "CAJAMARCA", -7.1638, -78.5003),
    ("070101", "CALLAO", "CALLAO", "CALLAO", -12.0566, -77.1181),
    ("080101", "CUSCO", "CUSCO", "CUSCO", -13.5320, -71.9675),
    ("090101", "HUANCAVELICA", "HUANCAVELICA", "HUANCAVELICA", -12.7864, -74.9764),
    ("100101", "HUANUCO", "HUANUCO", "HUANUCO", -9.9306, -76.2422),
    ("110101", "ICA", "ICA", "ICA", -14.0678, -75.7286),
    ("120101", "JUNIN", "HUANCAYO", "HUANCAYO", -12.0651, -75.2049),
    ("130101", "LA LIBERTAD", "TRUJILLO", "TRUJILLO", -8.1116, -79.0288),
    ("140101", "LAMBAYEQUE", "CHICLAYO", "CHICLAYO", -6.7714, -79.8409),
    ("150101", "LIMA", "LIMA", "LIMA", -12.0464, -77.0428),
    ("150122", "LIMA", "LIMA", "MIRAFLORES", -12.1211, -77.0297),
    ("150131", "LIMA", "LIMA", "SAN ISIDRO", -12.0977, -77.0365),
    ("160101", "LORETO", "MAYNAS", "IQUITOS", -3.7491, -73.2538),
    ("170101", "MADRE DE DIOS", "TAMBOPATA", "TAMBOPATA", -12.5933, -69.1891),
    ("180101", "MOQUEGUA", "MARISCAL NIETO", "MOQUEGUA", -17.1940, -70.9350),
    ("190101", "PASCO", "PASCO", "CHAUPIMARCA", -10.6828, -76.2564),
    ("200101", "PIURA", "PIURA", "PIURA", -5.1945, -80.6328),
    ("210101", "PUNO", "PUNO", "PUNO", -15.8402, -70.0219),
    ("211101", "PUNO", "SAN ROMAN", "JULIACA", -15.4997, -70.1333),
    ("220101", "SAN MARTIN", "MOYOBAMBA", "MOYOBAMBA", -6.0342, -76.9717),
    ("230101", "TACNA", "TACNA", "TACNA", -18.0146, -70.2536),
    ("240101", "TUMBES", "TUMBES", "TUMBES", -3.5669, -80.4515),
    ("250101", "UCAYALI", "CORONEL PORTILLO", "CALLERIA", -8.3791, -74.5539),
)

CENTROIDES: tuple[Centroide, ...] = tuple(
    Centroide(ubigeo, lat, lon) for ubigeo, *_, lat, lon in _DISTRITOS
)


def crear_catalogo() -> CatalogoUbigeo:
    departamentos: dict[str, str] = {}
    provincias: dict[str, str] = {}
    distritos: dict[str, str] = {}
    for ubigeo, departamento, provincia, distrito, _, _ in _DISTRITOS:
        codigo = CodigoUbigeo(ubigeo)
        departamentos[codigo.departamento] = departamento
        provincias[codigo.provincia] = provincia
        distritos[codigo.distrito] = distrito
    return CatalogoUbigeo(departamentos, provincias, distritos)


def crear_geolocalizador() -> GeolocalizadorPorCentroides:
    return GeolocalizadorPorCentroides(CENTROIDES)
