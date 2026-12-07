from __future__ import annotations

import logging
from datetime import date
from uuid import UUID

from domain.errores import EventoNoEncontrado, PublicacionFallida
from domain.evento import Evento, EventoEntrada
from domain.indicadores import Indicador, NivelGeografico, calcular_indicadores
from domain.puertos import Enriquecedor, PublicadorEventos, RepositorioEventos

logger = logging.getLogger("eventos.publicacion")


class RegistrarEvento:
    def __init__(
        self,
        repositorio: RepositorioEventos,
        enriquecedor: Enriquecedor,
        nodo: str,
        publicador: PublicadorEventos,
    ):
        self._repositorio = repositorio
        self._enriquecedor = enriquecedor
        self._nodo = nodo
        self._publicador = publicador

    def ejecutar(self, entrada: EventoEntrada, trace_id: str) -> Evento:
        evento = Evento(
            entrada=entrada,
            derivados=self._enriquecedor.derivar(entrada),
            trace_id=trace_id,
            nodo=self._nodo,
        )
        self._repositorio.guardar(evento)
        self._publicar(evento)
        return evento

    def _publicar(self, evento: Evento) -> None:
        # Se publica después de guardar: ningún consumidor recibe un evento que no existe. Si el
        # broker falla, el evento ya está registrado (la base es la fuente de verdad): se informa
        # en el log y /ready deja de estar listo, pero la petición no falla ni se duplica al
        # reintentarla. Garantizar la entrega exigiría una bandeja de salida (outbox).
        try:
            self._publicador.publicar(evento)
        except PublicacionFallida as error:
            logger.error(
                "evento.registrado sin publicar evento_id=%s trace_id=%s: %s",
                evento.id,
                evento.trace_id,
                error,
            )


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
