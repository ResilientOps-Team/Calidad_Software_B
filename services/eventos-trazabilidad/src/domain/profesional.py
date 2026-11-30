"""Datos derivados del profesional que registra el evento."""

from __future__ import annotations

import re
import unicodedata

# Prefijo de colegio (solo letras) + guion + número de colegiatura: CMP-012345, CEP-778.
_COLEGIATURA = re.compile(r"^([A-Za-z]+)-(\d+)$")


def normalizar_especialidad(especialidad: str) -> str:
    """Minúsculas, sin tildes y con espacios simples, para agrupar en indicadores."""
    sin_tildes = unicodedata.normalize("NFKD", especialidad).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.lower().split())


def colegio_profesional(profesional_id: str) -> str | None:
    coincidencia = _COLEGIATURA.match(profesional_id.strip())
    return coincidencia.group(1).upper() if coincidencia else None
