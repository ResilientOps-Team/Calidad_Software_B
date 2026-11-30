"""Indicadores agregados por nivel geográfico (consumidos por el tablero de G5)."""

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
    """(código, nombre) del lugar del evento en el nivel pedido; None si no tiene ubicación."""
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


def calcular_indicadores(
    eventos: Iterable[Evento], nivel: NivelGeografico, desde: date | None = None
) -> list[Indicador]:
    """Agrupa los eventos con ubicación conocida; ordena por total descendente y luego código."""
    totales: Counter[tuple[str, str]] = Counter()
    por_tipo: dict[tuple[str, str], Counter[str]] = {}
    por_turno: dict[tuple[str, str], Counter[str]] = {}

    for evento in eventos:
        d = evento.derivados
        if desde is not None and (d.fecha_local is None or d.fecha_local < desde.isoformat()):
            continue
        clave = _clave(d, nivel)
        if clave is None:
            continue
        totales[clave] += 1
        por_tipo.setdefault(clave, Counter())[evento.entrada.tipo.value] += 1
        if d.turno is not None:
            por_turno.setdefault(clave, Counter())[d.turno.value] += 1

    return [
        Indicador(
            codigo=codigo,
            nombre=nombre,
            total_eventos=total,
            por_tipo=dict(sorted(por_tipo[(codigo, nombre)].items())),
            por_turno=dict(sorted(por_turno.get((codigo, nombre), Counter()).items())),
        )
        for (codigo, nombre), total in sorted(totales.items(), key=lambda kv: (-kv[1], kv[0][0]))
    ]
