# Para pruebas y desarrollo; en el despliegue se usa CockroachDB (ATED_REPOSITORIO=cockroach).
from __future__ import annotations

from threading import Lock
from uuid import UUID

from domain.evento import Evento


class RepositorioEventosEnMemoria:
    def __init__(self) -> None:
        self._eventos: dict[UUID, Evento] = {}
        self._lock = Lock()

    def guardar(self, evento: Evento) -> None:
        with self._lock:
            self._eventos[evento.id] = evento

    def obtener(self, evento_id: UUID) -> Evento | None:
        return self._eventos.get(evento_id)

    def listar(self) -> list[Evento]:
        with self._lock:
            return list(self._eventos.values())

    def disponible(self) -> bool:
        return True
