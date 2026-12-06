from __future__ import annotations

from typing import Protocol
from uuid import UUID

from domain.evento import DatosDerivados, Evento, EventoEntrada


class Enriquecedor(Protocol):
    def derivar(self, entrada: EventoEntrada) -> DatosDerivados: ...


class Geolocalizador(Protocol):
    def ubigeo_de(self, lat: float, lon: float) -> str | None: ...


class RepositorioEventos(Protocol):
    def guardar(self, evento: Evento) -> None: ...

    def obtener(self, evento_id: UUID) -> Evento | None: ...

    def listar(self) -> list[Evento]: ...

    def disponible(self) -> bool:
        """Si puede atender lecturas y escrituras ahora mismo (lo usa `/ready`)."""
        ...
