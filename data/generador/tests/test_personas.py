from __future__ import annotations

import random
import re

import pytest

from generador.personas import (
    DOMINIO_CORREO,
    EDAD_MAXIMA,
    EDAD_MINIMA,
    FECHA_REFERENCIA,
    Persona,
    generar_personas,
)


@pytest.fixture(scope="module")
def personas() -> list[Persona]:
    return generar_personas(3000, random.Random(7))


def test_cantidad_e_ids_correlativos(personas: list[Persona]) -> None:
    assert len(personas) == 3000
    assert personas[0].id == "P-0000001"
    assert personas[-1].id == "P-0003000"


def test_dni_de_8_digitos_y_unico(personas: list[Persona]) -> None:
    dnis = [p.dni for p in personas]

    assert all(re.fullmatch(r"\d{8}", d) for d in dnis)
    assert len(set(dnis)) == len(dnis)
    assert any(d.startswith("0") for d in dnis)  # necesarios para el error "dni_sin_cero"


def test_edades_entre_18_y_90(personas: list[Persona]) -> None:
    for p in personas:
        edad = (FECHA_REFERENCIA - p.fecha_nacimiento).days / 365.25
        assert EDAD_MINIMA - 0.01 <= edad <= EDAD_MAXIMA + 0.01


def test_correo_ficticio_unico_y_ascii(personas: list[Persona]) -> None:
    correos = [p.correo for p in personas]

    assert len(set(correos)) == len(correos)
    assert all(c.isascii() and c.endswith("@" + DOMINIO_CORREO) and " " not in c for c in correos)


def test_datos_de_productor(personas: list[Persona]) -> None:
    assert all(re.fullmatch(r"9\d{8}", p.celular) for p in personas)
    assert all(0 < p.hectareas <= 50 for p in personas)
    assert "Fresa" in {p.cultivo for p in personas}


def test_hay_personas_con_uno_y_dos_nombres(personas: list[Persona]) -> None:
    cantidades = {len(p.nombres.split()) for p in personas}

    assert cantidades == {1, 2}


def test_misma_semilla_mismas_personas() -> None:
    assert generar_personas(50, random.Random(1)) == generar_personas(50, random.Random(1))
    assert generar_personas(50, random.Random(1)) != generar_personas(50, random.Random(2))


def test_cantidad_negativa_es_error() -> None:
    with pytest.raises(ValueError, match="negativa"):
        generar_personas(-1, random.Random(0))
