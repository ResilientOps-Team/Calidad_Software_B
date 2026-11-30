"""Kata TDD (EVT-04): derivar distrito, provincia y región a partir de un código de ubigeo."""

from __future__ import annotations

import pytest

from domain.evento import MacroRegion
from domain.ubigeo import CatalogoUbigeo, CodigoUbigeo, UbigeoDesconocido, UbigeoInvalido

CATALOGO = CatalogoUbigeo(
    departamentos={"15": "LIMA", "21": "PUNO"},
    provincias={"1501": "LIMA", "2101": "PUNO", "2111": "SAN ROMAN"},
    distritos={"150122": "MIRAFLORES", "210101": "PUNO", "211101": "JULIACA"},
)


class TestCodigoUbigeo:
    def test_descompone_en_departamento_provincia_y_distrito(self) -> None:
        codigo = CodigoUbigeo("210101")

        assert codigo.departamento == "21"
        assert codigo.provincia == "2101"
        assert codigo.distrito == "210101"

    def test_ignora_espacios_alrededor(self) -> None:
        assert CodigoUbigeo(" 150122 ").distrito == "150122"

    @pytest.mark.parametrize(
        "valor",
        [
            "",
            "21010",  # 5 dígitos
            "2101011",  # 7 dígitos
            "21A101",  # no numérico
            "000101",  # departamento 00 no existe
            "260101",  # solo hay 25 departamentos
            "210001",  # provincia 00 no existe
            "210100",  # distrito 00 no existe
        ],
    )
    def test_rechaza_codigos_mal_formados(self, valor: str) -> None:
        with pytest.raises(UbigeoInvalido):
            CodigoUbigeo(valor)


class TestCatalogoUbigeo:
    @pytest.mark.parametrize(
        ("codigo", "distrito", "provincia", "region"),
        [
            ("210101", "PUNO", "PUNO", "PUNO"),
            ("211101", "JULIACA", "SAN ROMAN", "PUNO"),
            ("150122", "MIRAFLORES", "LIMA", "LIMA"),
        ],
    )
    def test_deriva_distrito_provincia_y_region(
        self, codigo: str, distrito: str, provincia: str, region: str
    ) -> None:
        ubicacion = CATALOGO.resolver(codigo)

        assert ubicacion.ubigeo == codigo
        assert ubicacion.distrito == distrito
        assert ubicacion.provincia == provincia
        assert ubicacion.region == region

    def test_codigo_bien_formado_pero_ausente_lanza_desconocido(self) -> None:
        with pytest.raises(UbigeoDesconocido):
            CATALOGO.resolver("210102")

    def test_codigo_mal_formado_lanza_invalido(self) -> None:
        with pytest.raises(UbigeoInvalido):
            CATALOGO.resolver("21-101")

    @pytest.mark.parametrize(
        ("codigo", "macro"),
        [
            ("210101", MacroRegion.SUR),  # Puno
            ("150122", MacroRegion.CENTRO),  # Lima
        ],
    )
    def test_deriva_macro_region(self, codigo: str, macro: MacroRegion) -> None:
        assert CATALOGO.resolver(codigo).macro_region == macro
