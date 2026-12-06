from __future__ import annotations

from typing import Protocol


class ColaMensajes(Protocol):
    """Puerto de publicación hacia el broker (NOT-03 / NOT-04)."""

    def publicar(self, cola: str, cuerpo: bytes, headers: dict[str, str]) -> None: ...


class ClientePadron(Protocol):
    """Puerto hacia el padrón (NOT-03 / NOT-06 / NOT-07)."""

    def listar_productores(
        self, *, cultivo: str, region: str | None, pagina: int, tamano: int
    ) -> list[dict[str, object]]: ...
