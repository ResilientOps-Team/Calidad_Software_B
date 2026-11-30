"""EVT-07: datos derivados del profesional que registra el evento."""

from __future__ import annotations

import pytest

from domain.profesional import colegio_profesional, normalizar_especialidad


@pytest.mark.parametrize(
    ("especialidad", "esperado"),
    [
        ("medicina general", "medicina general"),
        ("  Medicina   General ", "medicina general"),
        ("Pediatría", "pediatria"),
        ("GINECOLOGÍA Y OBSTETRICIA", "ginecologia y obstetricia"),
        ("Enfermería", "enfermeria"),
    ],
)
def test_normaliza_especialidad(especialidad: str, esperado: str) -> None:
    assert normalizar_especialidad(especialidad) == esperado


@pytest.mark.parametrize(
    ("profesional_id", "colegio"),
    [
        ("CMP-012345", "CMP"),  # Colegio Médico del Perú
        ("cep-778", "CEP"),  # Colegio de Enfermeros del Perú
        (" CQFP-1 ", "CQFP"),  # Colegio Químico Farmacéutico del Perú
    ],
)
def test_extrae_colegio_profesional(profesional_id: str, colegio: str) -> None:
    assert colegio_profesional(profesional_id) == colegio


@pytest.mark.parametrize("profesional_id", ["012345", "CMP012345", "-123", "CMP-", "C1P-123"])
def test_sin_prefijo_de_colegio_reconocible_devuelve_none(profesional_id: str) -> None:
    assert colegio_profesional(profesional_id) is None
