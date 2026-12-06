from __future__ import annotations

from enum import StrEnum


class EstadoCampana(StrEnum):
    """Estados previstos para NOT-02 / NOT-03 / NOT-04."""

    BORRADOR = "borrador"
    EN_COLA = "en_cola"
    ENVIANDO = "enviando"
    EN_ESPERA = "en_espera"
    COMPLETADA = "completada"
    FALLIDA = "fallida"
