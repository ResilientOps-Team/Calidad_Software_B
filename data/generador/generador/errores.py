"""Errores intencionales que cada ministerio introduce al registrar a una persona.

Cada error se aplica con su probabilidad, de forma independiente, a un `Registro`. Solo se
anota en la verdad si de verdad cambió algo (quitar tildes a "Ana" no cuenta).
"""

from __future__ import annotations

import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from generador.personas import Persona, sin_tildes


class TipoError(StrEnum):
    SIN_TILDES = "sin_tildes"
    TYPO = "typo"
    APELLIDOS_JUNTOS = "apellidos_juntos"
    SIN_APELLIDO_MATERNO = "sin_apellido_materno"
    SEGUNDO_NOMBRE_OMITIDO = "segundo_nombre_omitido"
    ESPACIOS_EXTRA = "espacios_extra"
    DNI_FALTANTE = "dni_faltante"
    DNI_SIN_CERO = "dni_sin_cero"
    FECHA_FALTANTE = "fecha_faltante"


# Probabilidad de que un registro tenga cada error (si el error aplica a su fuente).
PROBABILIDADES: dict[TipoError, float] = {
    TipoError.SIN_TILDES: 0.25,
    TipoError.TYPO: 0.08,
    TipoError.APELLIDOS_JUNTOS: 0.06,
    TipoError.SIN_APELLIDO_MATERNO: 0.04,
    TipoError.SEGUNDO_NOMBRE_OMITIDO: 0.10,
    TipoError.ESPACIOS_EXTRA: 0.05,
    TipoError.DNI_FALTANTE: 0.07,
    TipoError.DNI_SIN_CERO: 0.60,
    TipoError.FECHA_FALTANTE: 0.03,
}


@dataclass
class Registro:
    """Datos de una persona tal como los anotó una fuente (antes de darles su formato)."""

    dni: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    fecha_nacimiento: date | None

    @classmethod
    def desde(cls, persona: Persona) -> Registro:
        return cls(
            dni=persona.dni,
            nombres=persona.nombres,
            apellido_paterno=persona.apellido_paterno,
            apellido_materno=persona.apellido_materno,
            fecha_nacimiento=persona.fecha_nacimiento,
        )


def aplicar_errores(
    registro: Registro, aplicables: Iterable[TipoError], rng: random.Random
) -> list[TipoError]:
    """Modifica `registro` y devuelve los errores que lo cambiaron, en el orden de `TipoError`."""
    permitidos = set(aplicables)
    aplicados: list[TipoError] = []
    for tipo in TipoError:
        sorteado = tipo in permitidos and rng.random() < PROBABILIDADES[tipo]
        if sorteado and _APLICAR[tipo](registro, rng):
            aplicados.append(tipo)
    return aplicados


# Sustituciones fonéticas frecuentes al transcribir apellidos de oído.
_SUSTITUCIONES: tuple[tuple[str, str], ...] = (
    ("s", "z"), ("z", "s"), ("v", "b"), ("b", "v"), ("ll", "y"), ("y", "ll"),
    ("hu", "gu"), ("gu", "hu"), ("ce", "se"), ("ci", "si"), ("cc", "c"),
)


def introducir_typo(texto: str, rng: random.Random) -> str:
    """`texto` con un error de tipeo o de transcripción (distinto si tiene al menos 2 letras)."""
    candidatos = [
        texto[:i] + _con_caso(texto[i : i + len(a)], b) + texto[i + len(a) :]
        for a, b in _SUSTITUCIONES
        for i in _posiciones(texto.lower(), a)
    ]
    letras = [i for i, c in enumerate(texto) if c.isalpha()]
    for i in letras:
        candidatos.append(texto[:i] + texto[i + 1 :])  # letra omitida
        candidatos.append(texto[: i + 1] + texto[i] + texto[i + 1 :])  # letra repetida
        if i + 1 < len(texto) and texto[i + 1].isalpha() and texto[i] != texto[i + 1]:
            candidatos.append(texto[:i] + texto[i + 1] + texto[i] + texto[i + 2 :])  # transpuestas
    validos = [c for c in candidatos if c != texto and any(ch.isalpha() for ch in c)]
    return rng.choice(validos) if validos else texto


def _posiciones(texto: str, patron: str) -> list[int]:
    return [i for i in range(len(texto)) if texto.startswith(patron, i)]


def _con_caso(original: str, reemplazo: str) -> str:
    if len(original) > 1 and original.isupper():
        return reemplazo.upper()
    if original[0].isupper():
        return reemplazo.capitalize()
    return reemplazo


def _sin_tildes(r: Registro, _: random.Random) -> bool:
    antes = (r.nombres, r.apellido_paterno, r.apellido_materno)
    r.nombres, r.apellido_paterno, r.apellido_materno = (sin_tildes(c) for c in antes)
    return antes != (r.nombres, r.apellido_paterno, r.apellido_materno)


def _typo(r: Registro, rng: random.Random) -> bool:
    campo = rng.choice([c for c in _CAMPOS_NOMBRE if getattr(r, c)])
    antes = getattr(r, campo)
    setattr(r, campo, introducir_typo(antes, rng))
    return bool(getattr(r, campo) != antes)


def _apellidos_juntos(r: Registro, _: random.Random) -> bool:
    if not r.apellido_materno:
        return False
    r.apellido_paterno = f"{r.apellido_paterno} {r.apellido_materno}"
    r.apellido_materno = ""
    return True


def _sin_apellido_materno(r: Registro, _: random.Random) -> bool:
    if not r.apellido_materno:
        return False
    r.apellido_materno = ""
    return True


def _segundo_nombre_omitido(r: Registro, _: random.Random) -> bool:
    partes = r.nombres.split()
    if len(partes) < 2:
        return False
    r.nombres = partes[0]
    return True


def _espacios_extra(r: Registro, rng: random.Random) -> bool:
    campo = rng.choice([c for c in _CAMPOS_NOMBRE if getattr(r, c)])
    valor: str = getattr(r, campo)
    if " " in valor and rng.random() < 0.5:
        valor = valor.replace(" ", "  ", 1)
    else:
        valor = rng.choice((f" {valor}", f"{valor} ", f"  {valor}  "))
    setattr(r, campo, valor)
    return True


def _dni_faltante(r: Registro, _: random.Random) -> bool:
    if not r.dni:
        return False
    r.dni = ""
    return True


def _dni_sin_cero(r: Registro, _: random.Random) -> bool:
    """Una hoja de cálculo que guarda el DNI como número pierde los ceros a la izquierda."""
    if not r.dni.startswith("0"):
        return False
    r.dni = r.dni.lstrip("0")
    return True


def _fecha_faltante(r: Registro, _: random.Random) -> bool:
    if r.fecha_nacimiento is None:
        return False
    r.fecha_nacimiento = None
    return True


_CAMPOS_NOMBRE = ("nombres", "apellido_paterno", "apellido_materno")

_APLICAR: dict[TipoError, Callable[[Registro, random.Random], bool]] = {
    TipoError.SIN_TILDES: _sin_tildes,
    TipoError.TYPO: _typo,
    TipoError.APELLIDOS_JUNTOS: _apellidos_juntos,
    TipoError.SIN_APELLIDO_MATERNO: _sin_apellido_materno,
    TipoError.SEGUNDO_NOMBRE_OMITIDO: _segundo_nombre_omitido,
    TipoError.ESPACIOS_EXTRA: _espacios_extra,
    TipoError.DNI_FALTANTE: _dni_faltante,
    TipoError.DNI_SIN_CERO: _dni_sin_cero,
    TipoError.FECHA_FALTANTE: _fecha_faltante,
}
