from __future__ import annotations

from uuid import UUID

from domain.campana import Campana
from domain.errores import CampanaNoEncontrada


class RepositorioCampanasEnMemoria:
    def __init__(self) -> None:
        self._campanas: dict[UUID, Campana] = {}

    def guardar(self, campana: Campana) -> None:
        self._campanas[campana.id] = campana

    def obtener(self, campana_id: UUID) -> Campana:
        try:
            return self._campanas[campana_id]
        except KeyError as exc:
            raise CampanaNoEncontrada(f"no existe la campaña {campana_id}") from exc
