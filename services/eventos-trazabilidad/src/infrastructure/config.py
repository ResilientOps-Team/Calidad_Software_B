from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    service_name: str
    version: str
    nodo: str

    @classmethod
    def desde_entorno(cls) -> Config:
        return cls(
            service_name=os.getenv("ATED_SERVICE_NAME", "eventos-trazabilidad"),
            version=os.getenv("ATED_SERVICE_VERSION", "0.1.0"),
            nodo=os.getenv("ATED_NODO", "centro"),
        )
