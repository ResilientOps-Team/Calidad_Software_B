from __future__ import annotations

from uuid import UUID

from domain.campana import Campana, CriteriosSegmentacion
from domain.errores import NoImplementado
from domain.planificar import PlanificarCampana
from domain.puertos import ClientePadron


class CrearBorradorCampana:
    """NOT-02: crea la campaña en dominio (estimación vía padrón mockeable)."""

    def __init__(self, planificar: PlanificarCampana) -> None:
        self._planificar = planificar

    def ejecutar(
        self,
        *,
        nombre: str,
        plantilla: str,
        criterios: CriteriosSegmentacion,
        trace_id: str | None = None,
    ) -> Campana:
        return self._planificar.crear_borrador(
            nombre=nombre,
            plantilla=plantilla,
            criterios=criterios,
            trace_id=trace_id,
        )


class CrearCampana:
    """NOT-03: segmentar productores, encolar un mensaje por destinatario."""

    def __init__(self, padron: ClientePadron | None = None) -> None:
        self._padron = padron

    def ejecutar(self, _cuerpo: object, *, trace_id: str) -> object:
        raise NoImplementado(
            "Crear/encolar campaña se implementa en NOT-03 "
            f"(trace_id={trace_id})"
        )


class ObtenerCampana:
    """NOT-05: consultar avance y throughput de una campaña."""

    def ejecutar(self, campana_id: UUID) -> object:
        raise NoImplementado(
            f"Consultar campaña {campana_id} se implementa en NOT-05"
        )
