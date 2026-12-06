"""La muestra versionada en muestra/ debe ser exactamente lo que genera el código actual."""

from __future__ import annotations

from pathlib import Path

from generador.generacion import Parametros, generar

MUESTRA = Path(__file__).resolve().parents[1] / "muestra"
# Si esta prueba falla tras cambiar el generador, regenera la muestra con:
#   python -m generador --personas 200 --duplicados 15% --salida muestra


def test_muestra_al_dia_con_el_generador(tmp_path: Path) -> None:
    generar(Parametros(personas=200, duplicados=0.15, salida=tmp_path, semilla=2026))

    generados = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file())
    assert generados
    for archivo in generados:
        assert (MUESTRA / archivo).read_bytes() == (tmp_path / archivo).read_bytes(), archivo
