# Para pruebas y desarrollo; en el despliegue se publica en RabbitMQ (ATED_PUBLICADOR=rabbitmq).
from __future__ import annotations

from threading import Lock

from domain.evento import Evento


class PublicadorEventosEnMemoria:
    def __init__(self) -> None:
        self._publicados: list[Evento] = []
        self._lock = Lock()

    @property
    def publicados(self) -> list[Evento]:
        with self._lock:
            return list(self._publicados)

    def publicar(self, evento: Evento) -> None:
        with self._lock:
            self._publicados.append(evento)

    def disponible(self) -> bool:
        return True
