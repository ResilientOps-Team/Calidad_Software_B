from __future__ import annotations

from typing import Protocol

from domain.campana import CriteriosSegmentacion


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
    """Puerto de publicación hacia el broker (NOT-03 / NOT-04)."""

    def publicar(self, cola: str, cuerpo: bytes, headers: dict[str, str]) -> None: ...


class ClientePadron(Protocol):
    """Puerto hacia el padrón (NOT-03 / NOT-06 / NOT-07)."""

    def listar_productores(
        self,
        *,
        cultivo: str,
        regiones: tuple[str, ...] | None,
        pagina: int,
        tamano: int,
    ) -> list[Productor]: ...

    def contar_productores(self, criterios: CriteriosSegmentacion) -> int: ...
