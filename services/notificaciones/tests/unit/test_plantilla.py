from __future__ import annotations

import pytest

from domain.plantilla import MARCADORES, marcadores_desconocidos


@pytest.mark.parametrize(
    ("texto", "desconocidos"),
    [
        ("Sin marcadores", []),
        ("Hola {nombres}, su {cultivo} en {region}", []),
        ("Hola {apellido}", ["apellido"]),
        ("{x} {y} {x}", ["x", "y"]),
        ("Vacío {}", [""]),
        ("Llaves sueltas { y }", [" y "]),
        ("Mayúsculas {Nombres}", ["Nombres"]),
    ],
)
def test_marcadores_desconocidos(texto: str, desconocidos: list[str]) -> None:
    assert marcadores_desconocidos(texto) == desconocidos


def test_marcadores_permitidos() -> None:
    assert MARCADORES == ("nombres", "cultivo", "region")
