from __future__ import annotations

from domain.campana import Campana, CriteriosSegmentacion
from domain.errores import CampanaInvalida
from domain.puertos import ClientePadron


class PlanificarCampana:
    """Arma una campaña en borrador y estima destinatarios con el padrón."""

    def __init__(self, padron: ClientePadron) -> None:
        self._padron = padron

    def crear_borrador(
        self,
        *,
        nombre: str,
        plantilla: str,
        criterios: CriteriosSegmentacion,
        trace_id: str | None = None,
    ) -> Campana:
        campana = Campana.crear(
            nombre=nombre,
            plantilla=plantilla,
            criterios=criterios,
            trace_id=trace_id,
        )
        total = self._padron.contar_productores(criterios)
        if total < 0:
            raise CampanaInvalida("el padrón devolvió un total inválido")
        # Solo estima; el encolado real (NOT-03) fija el total al pasar a EN_COLA.
        campana.total = total
        return campana

    def preparar_envio(self, campana: Campana) -> Campana:
        total = self._padron.contar_productores(campana.criterios)
        if total <= 0:
            raise CampanaInvalida("no hay productores para los criterios indicados")
        campana.encolar(total)
        return campana
