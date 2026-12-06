# TODO(NOT-02): entidad Campana (criterios, plantilla, transiciones de estado, avance y
# throughput) con TDD. Por ahora solo los valores que fija el contrato.
from __future__ import annotations

from enum import StrEnum


class EstadoCampana(StrEnum):
    PENDIENTE = "pendiente"
    EN_ESPERA = "en_espera"
    ENCOLANDO = "encolando"
    ENVIANDO = "enviando"
    COMPLETADA = "completada"
