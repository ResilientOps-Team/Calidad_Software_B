from __future__ import annotations

from typing import Protocol
from uuid import UUID

from domain.evento import DatosDerivados, Evento, EventoEntrada


class Enriquecedor(Protocol):
    def derivar(self, entrada: EventoEntrada) -> DatosDerivados: ...


class RepositorioEventos(Protocol):
    def guardar(self, evento: Evento) -> None: ...

    def obtener(self, evento_id: UUID) -> Evento | None: ...
