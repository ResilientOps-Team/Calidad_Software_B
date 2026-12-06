from __future__ import annotations

import re
import unicodedata

# Colegiatura: CMP-012345, CEP-778.
_COLEGIATURA = re.compile(r"^([A-Za-z]+)-(\d+)$")


def normalizar_especialidad(especialidad: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", especialidad).encode("ascii", "ignore").decode()
    return " ".join(sin_tildes.lower().split())


def colegio_profesional(profesional_id: str) -> str | None:
    coincidencia = _COLEGIATURA.match(profesional_id.strip())
    return coincidencia.group(1).upper() if coincidencia else None
