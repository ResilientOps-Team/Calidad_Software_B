from __future__ import annotations

from datetime import date
from uuid import UUID

from domain.errores import EventoNoEncontrado
from domain.evento import Evento, EventoEntrada
from domain.indicadores import Indicador, NivelGeografico, calcular_indicadores
from domain.puertos import Enriquecedor, RepositorioEventos


class RegistrarEvento:
    def __init__(self, repositorio: RepositorioEventos, enriquecedor: Enriquecedor, nodo: str):
        self._repositorio = repositorio
        self._enriquecedor = enriquecedor
        self._nodo = nodo

    def ejecutar(self, entrada: EventoEntrada, trace_id: str) -> Evento:
        evento = Evento(
            entrada=entrada,
            derivados=self._enriquecedor.derivar(entrada),
            trace_id=trace_id,
            nodo=self._nodo,
        )
        self._repositorio.guardar(evento)
        return evento


class ObtenerEvento:
    def __init__(self, repositorio: RepositorioEventos):
        self._repositorio = repositorio

    def ejecutar(self, evento_id: UUID) -> Evento:
        evento = self._repositorio.obtener(evento_id)
        if evento is None:
            raise EventoNoEncontrado(f"No existe el evento {evento_id}")
        return evento


class ConsultarIndicadores:
    # TODO(EVT-09): con CockroachDB, agregar en SQL en lugar de traer todos los eventos.
    def __init__(self, repositorio: RepositorioEventos):
        self._repositorio = repositorio

    def ejecutar(self, nivel: NivelGeografico, desde: date | None) -> list[Indicador]:
        return calcular_indicadores(self._repositorio.listar(), nivel, desde)
