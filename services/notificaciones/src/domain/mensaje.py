from __future__ import annotations

import time
from dataclasses import dataclass, field
from uuid import UUID


@dataclass
class MensajeCampana:
    campana_id: UUID
    productor_id: str
    correo: str
    cuerpo: str
    trace_id: str | None = None
    intentos: int = 0
    # Instante (epoch, segundos) en que se encoló. Se conserva en los reintentos: el SLO de
    # entrega cuenta desde el primer encolado hasta el resultado final.
    encolado_en: float = field(default_factory=time.time)
