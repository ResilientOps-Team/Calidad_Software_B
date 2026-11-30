from __future__ import annotations

from dataclasses import replace
from datetime import datetime

import pytest

from domain.errores import EventoInvalido
from domain.evento import EventoEntrada


def test_entrada_valida_se_crea(entrada_aspirina: EventoEntrada) -> None:
    assert entrada_aspirina.medicamento == "aspirina 100 mg"


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("lat", -90.1),
        ("lat", 90.1),
        ("lon", -180.1),
        ("lon", 180.1),
        ("medicamento", "   "),
        ("profesional_id", ""),
        ("especialidad", ""),
        ("timestamp", datetime(2026, 11, 30, 9, 15)),  # sin zona horaria
    ],
)
def test_entrada_invalida_se_rechaza(
    entrada_aspirina: EventoEntrada, campo: str, valor: object
) -> None:
    with pytest.raises(EventoInvalido):
        replace(entrada_aspirina, **{campo: valor})
