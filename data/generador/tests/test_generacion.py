"""Prueba de punta a punta: genera los archivos y los vuelve a leer como lo haría el padrón."""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from generador.errores import TipoError
from generador.fuentes import FUENTES, Fuente
from generador.generacion import Parametros, generar

PERSONAS = 2000


def leer_fuente(salida: Path, fuente: Fuente) -> list[dict[str, str]]:
    with (salida / fuente.archivo).open(encoding=fuente.codificacion, newline="") as f:
        return list(csv.DictReader(f, delimiter=fuente.delimitador))


def leer_csv(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def salida(tmp_path_factory: pytest.TempPathFactory) -> Path:
    carpeta = tmp_path_factory.mktemp("salida")
    generar(Parametros(personas=PERSONAS, duplicados=0.15, salida=carpeta, semilla=11))
    return carpeta


def test_genera_los_tres_csv_la_verdad_y_el_resumen(salida: Path) -> None:
    for fuente in FUENTES:
        assert (salida / fuente.archivo).is_file()
    assert (salida / "verdad" / "personas.csv").is_file()
    assert (salida / "verdad" / "registros.csv").is_file()
    assert (salida / "resumen.json").is_file()


def test_cada_csv_se_lee_con_su_propio_formato(salida: Path) -> None:
    for fuente in FUENTES:
        filas = leer_fuente(salida, fuente)
        assert filas, fuente.nombre
        assert tuple(filas[0]) == fuente.cabecera


def test_minagri_con_bom_y_fin_de_linea_windows(salida: Path) -> None:
    crudo = (salida / "minagri_productores.csv").read_bytes()

    assert crudo.startswith(b"\xef\xbb\xbf")
    assert b"\r\n" in crudo


def test_produce_en_latin1(salida: Path) -> None:
    crudo = (salida / "produce_administrados.csv").read_bytes()

    with pytest.raises(UnicodeDecodeError):
        crudo.decode("utf-8")


def test_15_por_ciento_de_personas_con_mas_de_un_registro(salida: Path) -> None:
    verdad = leer_csv(salida / "verdad" / "registros.csv")
    por_persona = Counter(fila["persona_id"] for fila in verdad)

    assert len(por_persona) == PERSONAS  # nadie se pierde
    assert sum(1 for n in por_persona.values() if n > 1) == round(PERSONAS * 0.15)
    assert max(por_persona.values()) <= 3


def test_hay_duplicados_entre_fuentes_y_dentro_de_una_misma_fuente(salida: Path) -> None:
    fuentes_por_persona: dict[str, list[str]] = defaultdict(list)
    for fila in leer_csv(salida / "verdad" / "registros.csv"):
        fuentes_por_persona[fila["persona_id"]].append(fila["fuente"])
    duplicadas = [f for f in fuentes_por_persona.values() if len(f) > 1]

    assert any(len(set(f)) > 1 for f in duplicadas)
    assert any(len(set(f)) < len(f) for f in duplicadas)


def test_la_verdad_cubre_exactamente_los_registros_de_los_csv(salida: Path) -> None:
    ids_csv = {
        (fuente.nombre, next(iter(fila.values())))
        for fuente in FUENTES
        for fila in leer_fuente(salida, fuente)
    }
    ids_verdad = {
        (fila["fuente"], fila["id_registro"])
        for fila in leer_csv(salida / "verdad" / "registros.csv")
    }

    assert ids_csv == ids_verdad


def test_aparecen_todos_los_tipos_de_error(salida: Path) -> None:
    verdad = leer_csv(salida / "verdad" / "registros.csv")
    vistos = {e for fila in verdad for e in fila["errores"].split("|") if e}

    assert vistos == {t.value for t in TipoError}


def test_registro_sin_errores_coincide_con_la_persona(salida: Path) -> None:
    personas = {p["persona_id"]: p for p in leer_csv(salida / "verdad" / "personas.csv")}
    verdad = {f["id_registro"]: f for f in leer_csv(salida / "verdad" / "registros.csv")}
    minsa = next(f for f in FUENTES if f.nombre == "MINSA")

    limpios = [f for f in leer_fuente(salida, minsa) if not verdad[f["id_registro"]]["errores"]]
    assert limpios
    for fila in limpios:
        p = personas[verdad[fila["id_registro"]]["persona_id"]]
        assert (fila["dni"], fila["nombres"], fila["apellido_paterno"]) == (
            p["dni"], p["nombres"], p["apellido_paterno"]
        )


def test_dni_faltante_deja_la_celda_vacia(salida: Path) -> None:
    verdad = {f["id_registro"]: f for f in leer_csv(salida / "verdad" / "registros.csv")}
    minsa = next(f for f in FUENTES if f.nombre == "MINSA")

    for fila in leer_fuente(salida, minsa):
        if "dni_faltante" in verdad[fila["id_registro"]]["errores"]:
            assert fila["dni"] == ""


def test_resumen_cuadra_con_los_archivos(salida: Path) -> None:
    resumen = json.loads((salida / "resumen.json").read_text(encoding="utf-8"))
    verdad = leer_csv(salida / "verdad" / "registros.csv")
    errores = Counter(e for fila in verdad for e in fila["errores"].split("|") if e)

    assert resumen["personas"] == PERSONAS
    assert resumen["personas_con_duplicado"] == round(PERSONAS * 0.15)
    assert resumen["registros_totales"] == len(verdad)
    for fuente in FUENTES:
        assert resumen["registros_por_fuente"][fuente.nombre] == len(leer_fuente(salida, fuente))
    assert resumen["errores"] == {t.value: errores[t.value] for t in TipoError}


def test_misma_semilla_mismos_archivos(tmp_path: Path) -> None:
    a, b, c = tmp_path / "a", tmp_path / "b", tmp_path / "c"
    generar(Parametros(personas=300, duplicados=0.2, salida=a, semilla=5))
    generar(Parametros(personas=300, duplicados=0.2, salida=b, semilla=5))
    generar(Parametros(personas=300, duplicados=0.2, salida=c, semilla=6))

    archivos = [p.relative_to(a) for p in sorted(a.rglob("*.*"))]
    assert len(archivos) == 6
    for archivo in archivos:
        assert (a / archivo).read_bytes() == (b / archivo).read_bytes(), archivo
    assert (a / FUENTES[0].archivo).read_bytes() != (c / FUENTES[0].archivo).read_bytes()


@pytest.mark.parametrize(("duplicados", "esperado"), [(0.0, 0), (1.0, 100)])
def test_extremos_de_duplicados(tmp_path: Path, duplicados: float, esperado: int) -> None:
    resumen = generar(Parametros(personas=100, duplicados=duplicados, salida=tmp_path))

    assert resumen.personas_con_duplicado == esperado
    assert resumen.registros_totales >= 100 + esperado


@pytest.mark.parametrize(
    ("personas", "duplicados"), [(0, 0.1), (10, -0.1), (10, 1.5)]
)
def test_parametros_invalidos(tmp_path: Path, personas: int, duplicados: float) -> None:
    with pytest.raises(ValueError):
        Parametros(personas=personas, duplicados=duplicados, salida=tmp_path)
