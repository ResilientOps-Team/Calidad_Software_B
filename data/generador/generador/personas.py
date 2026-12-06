"""Personas canónicas: la "verdad" de la que salen los registros de cada ministerio."""

from __future__ import annotations

import random
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta

from generador.catalogos import (
    ACTIVIDADES_PRODUCE,
    APELLIDOS,
    CULTIVOS,
    NOMBRES_FEMENINOS,
    NOMBRES_MASCULINOS,
    UBIGEOS,
    Ubigeo,
)

# Fecha fija (no "hoy") para que la misma semilla genere siempre las mismas edades.
FECHA_REFERENCIA = date(2026, 1, 1)
EDAD_MINIMA = 18
EDAD_MAXIMA = 90
PROBABILIDAD_SEGUNDO_NOMBRE = 0.55
# Dominio reservado para pruebas (RFC 2606): ningún correo generado existe.
DOMINIO_CORREO = "ated.test"
# Desde 01000000 para que ~9 % de los DNI empiece en 0 (caso "DNI sin cero" de MINAGRI).
_RANGO_DNI = range(1_000_000, 100_000_000)


@dataclass(frozen=True)
class Persona:
    id: str
    dni: str
    nombres: str
    apellido_paterno: str
    apellido_materno: str
    fecha_nacimiento: date
    sexo: str
    ubigeo: Ubigeo
    celular: str
    correo: str
    cultivo: str
    hectareas: float
    actividad: str


def sin_tildes(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def generar_personas(cantidad: int, rng: random.Random) -> list[Persona]:
    if cantidad < 0:
        raise ValueError("la cantidad de personas no puede ser negativa")
    dnis = rng.sample(_RANGO_DNI, cantidad)
    return [_generar_persona(i + 1, f"{dni:08d}", rng) for i, dni in enumerate(dnis)]


def _generar_persona(numero: int, dni: str, rng: random.Random) -> Persona:
    sexo = rng.choice(("M", "F"))
    nombres = _nombres(sexo, rng)
    paterno = rng.choice(APELLIDOS)
    materno = rng.choice(APELLIDOS)
    cultivos, pesos = zip(*CULTIVOS, strict=True)
    return Persona(
        id=f"P-{numero:07d}",
        dni=dni,
        nombres=nombres,
        apellido_paterno=paterno,
        apellido_materno=materno,
        fecha_nacimiento=_fecha_nacimiento(rng),
        sexo=sexo,
        ubigeo=rng.choice(UBIGEOS),
        celular="9" + "".join(rng.choices("0123456789", k=8)),
        correo=_correo(numero, nombres, paterno),
        cultivo=rng.choices(cultivos, weights=pesos)[0],
        hectareas=round(min(50.0, rng.lognormvariate(0.7, 0.8)), 2) or 0.01,
        actividad=rng.choice(ACTIVIDADES_PRODUCE),
    )


def _nombres(sexo: str, rng: random.Random) -> str:
    catalogo = NOMBRES_MASCULINOS if sexo == "M" else NOMBRES_FEMENINOS
    if rng.random() < PROBABILIDAD_SEGUNDO_NOMBRE:
        return " ".join(rng.sample(catalogo, 2))
    return rng.choice(catalogo)


def _fecha_nacimiento(rng: random.Random) -> date:
    mas_joven = FECHA_REFERENCIA.replace(year=FECHA_REFERENCIA.year - EDAD_MINIMA)
    mas_antigua = FECHA_REFERENCIA.replace(year=FECHA_REFERENCIA.year - EDAD_MAXIMA)
    return mas_antigua + timedelta(days=rng.randrange((mas_joven - mas_antigua).days + 1))


def _correo(numero: int, nombres: str, paterno: str) -> str:
    usuario = f"{nombres.split()[0]}.{paterno}".replace(" ", "")
    return f"{sin_tildes(usuario).lower()}.{numero}@{DOMINIO_CORREO}"
