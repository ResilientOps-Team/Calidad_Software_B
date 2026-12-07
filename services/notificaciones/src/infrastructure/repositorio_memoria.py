from __future__ import annotations

import copy
import threading
from collections.abc import Callable
from uuid import UUID

from domain.campana import Campana
from domain.errores import CampanaNoEncontrada


class RepositorioCampanasEnMemoria:
    def __init__(self) -> None:
        self._campanas: dict[UUID, Campana] = {}
        self._cerrojo = threading.Lock()

    def guardar(self, campana: Campana) -> None:
        with self._cerrojo:
            self._campanas[campana.id] = campana

    def obtener(self, campana_id: UUID) -> Campana:
        with self._cerrojo:
            return self._obtener(campana_id)

    def modificar(self, campana_id: UUID, cambio: Callable[[Campana], None]) -> Campana:
        with self._cerrojo:
            copia = copy.deepcopy(self._obtener(campana_id))
            cambio(copia)  # si falla, la original no se toca
            self._campanas[campana_id] = copia
            return copia

    def _obtener(self, campana_id: UUID) -> Campana:
        try:
            return self._campanas[campana_id]
        except KeyError as exc:
            raise CampanaNoEncontrada(f"no existe la campaña {campana_id}") from exc
