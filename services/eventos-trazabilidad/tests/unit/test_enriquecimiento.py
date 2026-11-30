"""EVT-06: un evento mínimo se enriquece con datos geográficos y temporales."""

from __future__ import annotations

from dataclasses import replace

import pytest

from domain.enriquecimiento import EnriquecedorEvento
from domain.evento import EventoEntrada, MacroRegion, Turno
from domain.geolocalizacion import Centroide, GeolocalizadorPorCentroides
from domain.ubigeo import CatalogoUbigeo

CATALOGO = CatalogoUbigeo(
    departamentos={"21": "PUNO"},
    provincias={"2101": "PUNO"},
    distritos={"210101": "PUNO"},
)


class GeolocalizadorFijo:
    def __init__(self, ubigeo: str | None) -> None:
        self._ubigeo = ubigeo

    def ubigeo_de(self, lat: float, lon: float) -> str | None:
        return self._ubigeo


@pytest.fixture
def enriquecedor() -> EnriquecedorEvento:
    geo = GeolocalizadorPorCentroides([Centroide("210101", -15.8402, -70.0219)])
    return EnriquecedorEvento(CATALOGO, geo)


def test_evento_aspirina_en_puno_deriva_ubicacion(
    enriquecedor: EnriquecedorEvento, entrada_aspirina: EventoEntrada
) -> None:
    d = enriquecedor.derivar(entrada_aspirina)

    assert d.ubigeo == "210101"
    assert d.distrito == "PUNO"
    assert d.provincia == "PUNO"
    assert d.region == "PUNO"
    assert d.macro_region == MacroRegion.SUR


def test_evento_aspirina_en_puno_deriva_datos_temporales(
    enriquecedor: EnriquecedorEvento, entrada_aspirina: EventoEntrada
) -> None:
    # 2026-11-30 09:15 -05:00 → lunes, turno mañana, SE 48 de 2026.
    d = enriquecedor.derivar(entrada_aspirina)

    assert d.fecha_local == "2026-11-30"
    assert d.hora_local == "09:15"
    assert d.dia_semana == "lunes"
    assert d.es_fin_de_semana is False
    assert d.turno == Turno.MANANA
    assert d.es_feriado is False
    assert d.semana_epidemiologica == 48
    assert d.anio_epidemiologico == 2026
    assert d.mes == 11
    assert d.trimestre == 4


def test_todos_los_datos_derivados_quedan_completos(
    enriquecedor: EnriquecedorEvento, entrada_aspirina: EventoEntrada
) -> None:
    d = enriquecedor.derivar(entrada_aspirina)

    assert all(valor is not None for valor in vars(d).values())


@pytest.mark.parametrize("ubigeo", [None, "210102"])  # sin ubigeo / ubigeo fuera del catálogo
def test_sin_ubicacion_conocida_igual_deriva_lo_temporal(
    entrada_aspirina: EventoEntrada, ubigeo: str | None
) -> None:
    d = EnriquecedorEvento(CATALOGO, GeolocalizadorFijo(ubigeo)).derivar(entrada_aspirina)

    assert d.ubigeo is None
    assert d.region is None
    assert d.macro_region is None
    assert d.turno == Turno.MANANA
    assert d.semana_epidemiologica == 48


def test_evento_de_madrugada_cae_en_turno_noche(
    enriquecedor: EnriquecedorEvento, entrada_aspirina: EventoEntrada
) -> None:
    madrugada = replace(entrada_aspirina, timestamp=entrada_aspirina.timestamp.replace(hour=3))

    assert enriquecedor.derivar(madrugada).turno == Turno.NOCHE


def test_evento_aspirina_deriva_datos_del_profesional_y_periodo(
    enriquecedor: EnriquecedorEvento, entrada_aspirina: EventoEntrada
) -> None:
    d = enriquecedor.derivar(entrada_aspirina)

    assert d.ubigeo_departamento == "21"
    assert d.ubigeo_provincia == "2101"
    assert d.especialidad_normalizada == "medicina general"
    assert d.colegio_profesional == "CMP"
    assert d.es_horario_laboral is True
    assert d.periodo == "2026-11"
    assert d.dia_del_anio == 334


def test_un_evento_de_7_campos_deriva_al_menos_20_datos(
    enriquecedor: EnriquecedorEvento, entrada_aspirina: EventoEntrada
) -> None:
    """Criterio de aceptación de EVT-07."""
    d = enriquecedor.derivar(entrada_aspirina)

    assert len(vars(entrada_aspirina)) == 7
    assert sum(valor is not None for valor in vars(d).values()) >= 20
