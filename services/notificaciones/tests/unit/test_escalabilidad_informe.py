"""Informe del experimento de escalabilidad: resumen, CSV y gráfico (EVT-17)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from carga.informe import Fila, a_csv, a_svg, resumir

MEDIDAS = {1: [19.0, 20.0, 21.0], 3: [55.0, 58.0, 61.0], 5: [80.0, 90.0, 100.0]}


def test_resumen_calcula_media_minimo_y_maximo_por_cantidad_de_workers() -> None:
    filas = resumir(MEDIDAS)

    tres = next(f for f in filas if f.workers == 3)
    assert (tres.media, tres.minimo, tres.maximo, tres.repeticiones) == (58.0, 55.0, 61.0, 3)


def test_las_filas_salen_ordenadas_por_workers() -> None:
    filas = resumir({5: [1.0], 1: [1.0], 3: [1.0]})

    assert [f.workers for f in filas] == [1, 3, 5]


def test_lo_ideal_es_escalar_linealmente_desde_la_primera_medida() -> None:
    filas = resumir(MEDIDAS)

    assert [f.ideal for f in filas] == [20.0, 60.0, 100.0]


def test_la_eficiencia_compara_lo_medido_con_lo_ideal() -> None:
    filas = resumir(MEDIDAS)

    assert [round(f.eficiencia, 3) for f in filas] == [1.0, 0.967, 0.9]


def test_si_la_base_no_es_un_worker_lo_ideal_se_escala_desde_ella() -> None:
    filas = resumir({2: [40.0], 4: [70.0]})

    assert [f.ideal for f in filas] == [40.0, 80.0]


def test_sin_medidas_es_un_error_claro() -> None:
    with pytest.raises(ValueError, match="medidas"):
        resumir({})


def test_csv_tiene_encabezado_y_una_fila_por_configuracion() -> None:
    lineas = a_csv(resumir(MEDIDAS)).strip().splitlines()

    assert lineas[0] == "workers,repeticiones,mensajes_por_s_media,minimo,maximo,ideal,eficiencia"
    assert lineas[2] == "3,3,58.00,55.00,61.00,60.00,0.97"
    assert len(lineas) == 4


def test_el_svg_es_xml_valido_con_un_punto_por_configuracion() -> None:
    raiz = ET.fromstring(a_svg(resumir(MEDIDAS), titulo="Mensajes/s vs. workers"))  # noqa: S314

    ns = {"s": "http://www.w3.org/2000/svg"}
    assert raiz.tag.endswith("svg")
    assert len(raiz.findall(".//s:circle", ns)) == 3
    assert len(raiz.findall(".//s:polyline", ns)) == 2  # medido e ideal


def test_el_svg_incluye_titulo_y_etiquetas_de_los_ejes() -> None:
    svg = a_svg(resumir(MEDIDAS), titulo="Mensajes/s vs. workers")

    assert "Mensajes/s vs. workers" in svg
    assert "workers" in svg
    assert "mensajes/s" in svg


def test_el_svg_con_una_sola_configuracion_no_falla() -> None:
    assert "<svg" in a_svg([Fila(1, 20.0, 19.0, 21.0, 3, 20.0, 1.0)], titulo="x")
