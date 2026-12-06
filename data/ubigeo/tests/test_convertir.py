from __future__ import annotations

import csv
from dataclasses import replace
from pathlib import Path

import pytest

import convertir
from convertir import Distrito, FuenteInvalida, a_csv, leer_fuente, validar


@pytest.fixture(scope="module")
def distritos() -> list[Distrito]:
    return leer_fuente()


def por_ubigeo(distritos: list[Distrito], ubigeo: str) -> Distrito:
    return next(d for d in distritos if d.ubigeo == ubigeo)


class TestFuenteOficial:
    def test_es_valida(self, distritos: list[Distrito]) -> None:
        assert validar(distritos) == []

    def test_totales_de_la_division_politica(self, distritos: list[Distrito]) -> None:
        assert len({d.ubigeo[:2] for d in distritos}) == 25
        assert len({d.ubigeo[:4] for d in distritos}) == 196
        assert len(distritos) == 1874

    @pytest.mark.parametrize(
        ("ubigeo", "departamento", "provincia", "distrito", "capital"),
        [
            ("010101", "AMAZONAS", "CHACHAPOYAS", "CHACHAPOYAS", "CHACHAPOYAS"),
            ("150101", "LIMA", "LIMA", "LIMA", "LIMA"),
            ("211101", "PUNO", "SAN ROMAN", "JULIACA", "JULIACA"),
            ("250101", "UCAYALI", "CORONEL PORTILLO", "CALLERIA", "PUCALLPA"),
        ],
    )
    def test_distritos_conocidos(
        self, distritos: list[Distrito], ubigeo: str, departamento: str, provincia: str,
        distrito: str, capital: str,
    ) -> None:
        d = por_ubigeo(distritos, ubigeo)

        assert (d.departamento, d.provincia, d.distrito, d.capital_legal) == (
            departamento, provincia, distrito, capital
        )

    def test_conserva_la_enie(self, distritos: list[Distrito]) -> None:
        assert por_ubigeo(distritos, "021806").distrito == "NEPEÑA"

    def test_no_cambia_los_nombres_oficiales(self, distritos: list[Distrito]) -> None:
        assert por_ubigeo(distritos, "030602").distrito == "ANCO_HUALLO"

    def test_separa_la_nota_al_pie_de_la_capital(self, distritos: list[Distrito]) -> None:
        d = por_ubigeo(distritos, "021207")

        assert (d.capital_legal, d.nota_capital) == ("PUEBLO LIBRE", "1")
        assert por_ubigeo(distritos, "010101").nota_capital == ""
        notas = sorted(int(x.nota_capital) for x in distritos if x.nota_capital)
        assert notas == [n for n in range(1, 19) if n != 17]  # la fuente no tiene la nota 17


class TestCsvNormalizado:
    def test_esta_al_dia_con_la_fuente(self) -> None:
        assert convertir.main(["--verificar"]) == 0

    def test_se_lee_como_utf8_con_coma(self, distritos: list[Distrito]) -> None:
        with convertir.DESTINO.open(encoding="utf-8", newline="") as f:
            filas = list(csv.DictReader(f))

        assert tuple(filas[0]) == convertir.CABECERA
        assert len(filas) == len(distritos)
        assert filas[0]["ubigeo"] == "010101"  # conserva el 0 inicial

    def test_main_escribe_el_csv(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, distritos: list[Distrito]
    ) -> None:
        destino = tmp_path / "ubigeo_distritos.csv"
        monkeypatch.setattr(convertir, "DESTINO", destino)

        assert convertir.main([]) == 0
        assert destino.read_bytes() == a_csv(distritos).encode("utf-8")
        assert b"\r\n" not in destino.read_bytes()

    def test_verificar_falla_si_el_csv_no_esta_al_dia(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        desactualizado = tmp_path / "ubigeo_distritos.csv"
        desactualizado.write_text("ubigeo\n", encoding="utf-8")
        monkeypatch.setattr(convertir, "DESTINO", desactualizado)

        assert convertir.main(["--verificar"]) == 1
        monkeypatch.setattr(convertir, "DESTINO", tmp_path / "no-existe.csv")
        assert convertir.main(["--verificar"]) == 1


class TestValidar:
    BASE = Distrito("010101", "AMAZONAS", "CHACHAPOYAS", "CHACHAPOYAS", "CHACHAPOYAS", "")

    def problemas(self, *distritos: Distrito) -> str:
        # Ignora los totales: estas pruebas usan catálogos pequeños.
        return " | ".join(p for p in validar(distritos) if not p.startswith("se esperaban"))

    def test_catalogo_minimo_valido(self) -> None:
        assert self.problemas(self.BASE) == ""

    def test_detecta_ubigeo_invalido(self) -> None:
        assert "ubigeo inválido" in self.problemas(replace(self.BASE, ubigeo="10101"))

    def test_detecta_repetidos(self) -> None:
        assert "repetidos" in self.problemas(self.BASE, self.BASE)

    def test_detecta_desorden(self) -> None:
        otro = replace(self.BASE, ubigeo="010102", distrito="ASUNCION")

        assert "ordenados" in self.problemas(otro, self.BASE)

    @pytest.mark.parametrize("nombre", ["", " ASUNCION", "ASUNCION ", "SAN  JUAN"])
    def test_detecta_nombres_vacios_o_con_espacios(self, nombre: str) -> None:
        assert "espacios" in self.problemas(replace(self.BASE, distrito=nombre))

    def test_detecta_nombres_incoherentes_por_nivel(self) -> None:
        otro = replace(self.BASE, ubigeo="010102", departamento="AMAZONA", provincia="OTRA")

        problemas = self.problemas(self.BASE, otro)

        assert "departamento 01 con varios nombres" in problemas
        assert "provincia 0101 con varios nombres" in problemas

    def test_detecta_totales_distintos(self) -> None:
        assert "se esperaban 1874 distritos y hay 1" in validar([self.BASE])

    def test_main_falla_con_una_fuente_invalida(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fuente = tmp_path / "fuente.csv"
        fuente.write_text(";".join(convertir.CABECERA_FUENTE) + "\n010101;A;B;C;D\n",
                          encoding="cp1252")
        monkeypatch.setattr(convertir, "FUENTE", fuente)

        assert convertir.main(["--verificar"]) == 1


class TestLeerFuente:
    def test_rechaza_otra_cabecera(self, tmp_path: Path) -> None:
        ruta = tmp_path / "otra.csv"
        ruta.write_text("a;b;c;d;e\n", encoding="cp1252")

        with pytest.raises(FuenteInvalida, match="cabecera"):
            leer_fuente(ruta)

    def test_rechaza_archivo_vacio(self, tmp_path: Path) -> None:
        ruta = tmp_path / "vacio.csv"
        ruta.write_text("", encoding="cp1252")

        with pytest.raises(FuenteInvalida, match="vacío"):
            leer_fuente(ruta)

    def test_rechaza_filas_incompletas(self, tmp_path: Path) -> None:
        ruta = tmp_path / "incompleta.csv"
        ruta.write_text(";".join(convertir.CABECERA_FUENTE) + "\n010101;AMAZONAS\n",
                        encoding="cp1252")

        with pytest.raises(FuenteInvalida, match="línea 2"):
            leer_fuente(ruta)
