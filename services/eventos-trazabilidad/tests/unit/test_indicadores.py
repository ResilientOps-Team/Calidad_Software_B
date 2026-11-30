"""EVT-08: indicadores agregados por nivel geográfico."""

from __future__ import annotations

from datetime import date

import pytest

from application.casos_uso import ConsultarIndicadores
from domain.evento import DatosDerivados, Evento, EventoEntrada, TipoEvento, Turno
from domain.indicadores import NivelGeografico, calcular_indicadores
from infrastructure.repositorio_memoria import RepositorioEventosEnMemoria

PUNO = {"ubigeo": "210101", "distrito": "PUNO", "provincia": "PUNO", "region": "PUNO"}
JULIACA = {"ubigeo": "211101", "distrito": "JULIACA", "provincia": "SAN ROMAN", "region": "PUNO"}
LIMA = {"ubigeo": "150101", "distrito": "LIMA", "provincia": "LIMA", "region": "LIMA"}


def _evento(
    entrada: EventoEntrada,
    lugar: dict[str, str] | None,
    fecha: str = "2026-11-30",
    turno: Turno = Turno.MANANA,
    tipo: TipoEvento = TipoEvento.ADMINISTRACION_MEDICAMENTO,
) -> Evento:
    ubicacion: dict[str, str] = {}
    if lugar:
        ubicacion = {
            **lugar,
            "ubigeo_departamento": lugar["ubigeo"][:2],
            "ubigeo_provincia": lugar["ubigeo"][:4],
        }
    derivados = DatosDerivados(**ubicacion, fecha_local=fecha, turno=turno)  # type: ignore[arg-type]
    return Evento(
        entrada=EventoEntrada(**{**vars(entrada), "tipo": tipo}),
        derivados=derivados,
        trace_id="t",
        nodo="sur",
    )


@pytest.fixture
def eventos(entrada_aspirina: EventoEntrada) -> list[Evento]:
    return [
        _evento(entrada_aspirina, PUNO),
        _evento(entrada_aspirina, PUNO, turno=Turno.NOCHE, tipo=TipoEvento.VACUNACION),
        _evento(entrada_aspirina, JULIACA, fecha="2026-10-15"),
        _evento(entrada_aspirina, LIMA),
        _evento(entrada_aspirina, None),  # sin ubicación: no cuenta
    ]


def test_por_region_agrupa_y_ordena_de_mayor_a_menor(eventos: list[Evento]) -> None:
    indicadores = calcular_indicadores(eventos, NivelGeografico.REGION)

    assert [(i.codigo, i.nombre, i.total_eventos) for i in indicadores] == [
        ("21", "PUNO", 3),
        ("15", "LIMA", 1),
    ]


def test_por_provincia(eventos: list[Evento]) -> None:
    indicadores = calcular_indicadores(eventos, NivelGeografico.PROVINCIA)

    assert [(i.codigo, i.nombre, i.total_eventos) for i in indicadores] == [
        ("2101", "PUNO", 2),
        ("1501", "LIMA", 1),
        ("2111", "SAN ROMAN", 1),
    ]


def test_por_distrito(eventos: list[Evento]) -> None:
    codigos = [i.codigo for i in calcular_indicadores(eventos, NivelGeografico.DISTRITO)]

    assert codigos == ["210101", "150101", "211101"]


def test_desglosa_por_tipo_y_turno(eventos: list[Evento]) -> None:
    puno = calcular_indicadores(eventos, NivelGeografico.DISTRITO)[0]

    assert puno.por_tipo == {"administracion_medicamento": 1, "vacunacion": 1}
    assert puno.por_turno == {"manana": 1, "noche": 1}


def test_filtra_desde_una_fecha_inclusive(eventos: list[Evento]) -> None:
    indicadores = calcular_indicadores(eventos, NivelGeografico.REGION, desde=date(2026, 11, 30))

    assert [(i.codigo, i.total_eventos) for i in indicadores] == [("21", 2), ("15", 1)]


def test_sin_eventos_no_hay_indicadores() -> None:
    assert calcular_indicadores([], NivelGeografico.REGION) == []


def test_caso_de_uso_consulta_los_eventos_del_repositorio(eventos: list[Evento]) -> None:
    repo = RepositorioEventosEnMemoria()
    for evento in eventos:
        repo.guardar(evento)

    indicadores = ConsultarIndicadores(repo).ejecutar(NivelGeografico.REGION, desde=None)

    assert sum(i.total_eventos for i in indicadores) == 4
