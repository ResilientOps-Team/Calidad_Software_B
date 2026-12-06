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


class PublicadorEventos(Protocol):
    def publicar(self, evento: Evento) -> None:
        """Publica `evento.registrado`; lanza `PublicacionFallida` si el broker no lo confirma."""
        ...

    def disponible(self) -> bool:
        """Si el broker responde ahora mismo (lo usa `/ready`)."""
        ...
