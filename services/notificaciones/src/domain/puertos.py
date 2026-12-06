from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Protocol
from uuid import UUID

from domain.campana import Campana, CriteriosSegmentacion
from domain.mensaje import MensajeCampana


class Productor(Protocol):
    @property
    def id(self) -> str: ...

    @property
    def cultivo(self) -> str: ...

    @property
    def region(self) -> str: ...

    @property
    def correo(self) -> str: ...


class ColaMensajes(Protocol):
    """Puerto de publicación/consumo (mock ahora; RabbitMQ en PLT-13)."""

    def publicar(self, cola: str, mensaje: MensajeCampana) -> None: ...

    def publicar_lote(self, cola: str, mensajes: Sequence[MensajeCampana]) -> None:
        """Publica varios mensajes de una vez, en orden y todo o nada.

        Confirmar cada mensaje por separado cuesta un viaje al disco del broker por mensaje.
        """
        ...

    def profundidad(self, cola: str) -> int: ...

    def consumir(self, cola: str) -> MensajeCampana | None: ...

    def ack(self, cola: str, mensaje: MensajeCampana) -> None: ...

    def enviar_a_dlq(self, cola: str, mensaje: MensajeCampana) -> None: ...


class ClientePadron(Protocol):
    """Puerto hacia el padrón (mock ahora; HTTP real en NOT-07)."""

    def listar_productores(
        self,
        *,
        cultivo: str,
        regiones: tuple[str, ...] | None,
        pagina: int,
        tamano: int,
    ) -> Sequence[Productor]: ...

    def contar_productores(self, criterios: CriteriosSegmentacion) -> int: ...


class RepositorioCampanas(Protocol):
    def guardar(self, campana: Campana) -> None: ...

    def obtener(self, campana_id: UUID) -> Campana: ...

    def modificar(self, campana_id: UUID, cambio: Callable[[Campana], None]) -> Campana:
        """Aplica `cambio` a la campaña de forma atómica y devuelve el resultado.

        Varios workers actualizan la misma campaña a la vez: leer, cambiar y guardar por separado
        perdería contadores. Si `cambio` lanza un error, la campaña no se modifica.
        """
        ...


class EnviadorCorreo(Protocol):
    """SMTP a Mailpit (mock en tests; real en NOT-04/PLT-13)."""

    def enviar(self, *, destinatario: str, asunto: str, cuerpo: str) -> None: ...
