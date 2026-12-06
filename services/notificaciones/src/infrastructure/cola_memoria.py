from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Sequence

from domain.mensaje import MensajeCampana


class ColaEnMemoria:
    """Cola in-process. Misma interfaz que usará RabbitMQ después."""

    def __init__(self) -> None:
        self._colas: dict[str, deque[MensajeCampana]] = defaultdict(deque)
        self._dlq: dict[str, deque[MensajeCampana]] = defaultdict(deque)
        self._inflight: dict[str, MensajeCampana] = {}

    def publicar(self, cola: str, mensaje: MensajeCampana) -> None:
        self._colas[cola].append(mensaje)

    def publicar_lote(self, cola: str, mensajes: Sequence[MensajeCampana]) -> None:
        self._colas[cola].extend(mensajes)

    def profundidad(self, cola: str) -> int:
        return len(self._colas[cola])

    def profundidad_dlq(self, cola: str) -> int:
        return len(self._dlq[cola])

    def consumir(self, cola: str) -> MensajeCampana | None:
        if not self._colas[cola]:
            return None
        mensaje = self._colas[cola].popleft()
        self._inflight[f"{cola}:{mensaje.productor_id}:{mensaje.campana_id}"] = mensaje
        return mensaje

    def ack(self, cola: str, mensaje: MensajeCampana) -> None:
        self._inflight.pop(f"{cola}:{mensaje.productor_id}:{mensaje.campana_id}", None)

    def enviar_a_dlq(self, cola: str, mensaje: MensajeCampana) -> None:
        self._inflight.pop(f"{cola}:{mensaje.productor_id}:{mensaje.campana_id}", None)
        self._dlq[cola].append(mensaje)

    def reencolar(self, cola: str, mensaje: MensajeCampana) -> None:
        self._inflight.pop(f"{cola}:{mensaje.productor_id}:{mensaje.campana_id}", None)
        mensaje.intentos += 1
        self._colas[cola].append(mensaje)
