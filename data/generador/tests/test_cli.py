from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pytest

from generador.cli import entero_positivo, main, porcentaje

RAIZ = Path(__file__).resolve().parents[1]


class TestPorcentaje:
    @pytest.mark.parametrize(
        ("texto", "fraccion"),
        [("15%", 0.15), ("15", 0.15), (" 15 % ", 0.15), ("0%", 0.0), ("100%", 1.0),
         ("2.5%", 0.025)],
    )
    def test_acepta_con_y_sin_signo(self, texto: str, fraccion: float) -> None:
        assert porcentaje(texto) == pytest.approx(fraccion)

    @pytest.mark.parametrize("texto", ["abc", "", "%", "-1%", "101%", "nan", "inf"])
    def test_rechaza_valores_invalidos(self, texto: str) -> None:
        with pytest.raises(argparse.ArgumentTypeError):
            porcentaje(texto)


class TestEnteroPositivo:
    def test_acepta_enteros_positivos(self) -> None:
        assert entero_positivo("100000") == 100_000

    @pytest.mark.parametrize("texto", ["0", "-5", "1.5", "mil"])
    def test_rechaza_el_resto(self, texto: str) -> None:
        with pytest.raises(argparse.ArgumentTypeError):
            entero_positivo(texto)


def test_main_genera_y_resume(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    codigo = main(["--personas", "200", "--duplicados", "15%", "--salida", str(tmp_path)])

    assert codigo == 0
    resumen = json.loads((tmp_path / "resumen.json").read_text(encoding="utf-8"))
    assert resumen["personas_con_duplicado"] == 30
    assert "200 personas, 30 con duplicado" in capsys.readouterr().out


def test_personas_es_obligatorio() -> None:
    with pytest.raises(SystemExit):
        main([])


def test_comando_del_criterio_de_aceptacion(tmp_path: Path) -> None:
    """`python -m generador --personas N --duplicados 15%` funciona sin instalar el paquete."""
    resultado = subprocess.run(
        [sys.executable, "-m", "generador", "--personas", "500", "--duplicados", "15%",
         "--salida", str(tmp_path)],
        cwd=RAIZ, capture_output=True, text=True, check=False,
    )

    assert resultado.returncode == 0, resultado.stderr
    assert (tmp_path / "minsa_pacientes.csv").is_file()
