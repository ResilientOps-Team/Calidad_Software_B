from __future__ import annotations

from uuid import UUID

from domain.errores import NoImplementado


class CrearCampana:
    """NOT-03: segmentar productores, encolar un mensaje por destinatario."""

    def ejecutar(self, _cuerpo: object, *, trace_id: str) -> object:
        raise NoImplementado(
            "Crear campaña se implementa en NOT-02/NOT-03 "
            f"(trace_id={trace_id})"
        )


class ObtenerCampana:
    """NOT-05: consultar avance y throughput de una campaña."""

    def ejecutar(self, campana_id: UUID) -> object:
        raise NoImplementado(
            f"Consultar campaña {campana_id} se implementa en NOT-05"
        )
