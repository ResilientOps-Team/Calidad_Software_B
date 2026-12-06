from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

from domain.evento import DatosDerivados, Evento


class NivelGeografico(StrEnum):
    REGION = "region"
    PROVINCIA = "provincia"
    DISTRITO = "distrito"


@dataclass(frozen=True)
class Indicador:
    codigo: str
    nombre: str
    total_eventos: int
    por_tipo: dict[str, int] = field(default_factory=dict)
    por_turno: dict[str, int] = field(default_factory=dict)


def _clave(derivados: DatosDerivados, nivel: NivelGeografico) -> tuple[str, str] | None:
    match nivel:
        case NivelGeografico.REGION:
            codigo, nombre = derivados.ubigeo_departamento, derivados.region
        case NivelGeografico.PROVINCIA:
            codigo, nombre = derivados.ubigeo_provincia, derivados.provincia
        case NivelGeografico.DISTRITO:
            codigo, nombre = derivados.ubigeo, derivados.distrito
    if codigo is None or nombre is None:
        return None
    return codigo, nombre


def _en_periodo(derivados: DatosDerivados, desde: date | None) -> bool:
    if desde is None:
        return True
    return derivados.fecha_local is not None and derivados.fecha_local >= desde.isoformat()


def _construir(
    totales: Counter[tuple[str, str]],
    por_tipo: dict[tuple[str, str], Counter[str]],
    por_turno: dict[tuple[str, str], Counter[str]],
) -> list[Indicador]:
    ordenados = sorted(totales.items(), key=lambda kv: (-kv[1], kv[0][0]))
    return [
        Indicador(
            codigo=clave[0],
            nombre=clave[1],
            total_eventos=total,
            por_tipo=dict(sorted(por_tipo[clave].items())),
            por_turno=dict(sorted(por_turno.get(clave, Counter()).items())),
        )
        for clave, total in ordenados
    ]


def calcular_indicadores(
    eventos: Iterable[Evento], nivel: NivelGeografico, desde: date | None = None
) -> list[Indicador]:
    totales: Counter[tuple[str, str]] = Counter()
    por_tipo: dict[tuple[str, str], Counter[str]] = {}
    por_turno: dict[tuple[str, str], Counter[str]] = {}

    for evento in eventos:
        d = evento.derivados
        clave = _clave(d, nivel) if _en_periodo(d, desde) else None
        if clave is None:
            continue
        totales[clave] += 1
        por_tipo.setdefault(clave, Counter())[evento.entrada.tipo.value] += 1
        if d.turno is not None:
            por_turno.setdefault(clave, Counter())[d.turno.value] += 1

    return _construir(totales, por_tipo, por_turno)
