from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass
class MensajeCampana:
    campana_id: UUID
    productor_id: str
    correo: str
    cuerpo: str
    trace_id: str | None = None
    intentos: int = 0
