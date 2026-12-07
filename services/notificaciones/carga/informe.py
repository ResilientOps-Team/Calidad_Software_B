"""Resumen, CSV y gráfico SVG del experimento de escalabilidad (EVT-17).

Sin dependencias: el SVG se escribe a mano para que el gráfico sea reproducible en cualquier
máquina y se vea directamente en GitHub.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import fmean

ANCHO, ALTO = 640, 400
MARGEN_IZQ, MARGEN_DER, MARGEN_SUP, MARGEN_INF = 70, 30, 50, 60


@dataclass(frozen=True)
class Fila:
    workers: int
    media: float  # mensajes/s
    minimo: float
    maximo: float
    repeticiones: int
    ideal: float  # lo que daría un escalado lineal desde la primera medida
    eficiencia: float  # media / ideal


def resumir(medidas: Mapping[int, Sequence[float]]) -> list[Fila]:
    if not medidas:
        raise ValueError("no hay medidas que resumir")
    base = min(medidas)
    por_worker = fmean(medidas[base]) / base
    filas = []
    for workers in sorted(medidas):
        valores = medidas[workers]
        media = fmean(valores)
        ideal = por_worker * workers
        filas.append(
            Fila(workers, media, min(valores), max(valores), len(valores), ideal, media / ideal)
        )
    return filas


def a_csv(filas: Sequence[Fila]) -> str:
    lineas = ["workers,repeticiones,mensajes_por_s_media,minimo,maximo,ideal,eficiencia"]
    lineas += [
        f"{f.workers},{f.repeticiones},{f.media:.2f},{f.minimo:.2f},{f.maximo:.2f},"
        f"{f.ideal:.2f},{f.eficiencia:.2f}"
        for f in filas
    ]
    return "\n".join(lineas) + "\n"


def a_svg(filas: Sequence[Fila], *, titulo: str) -> str:
    ancho_util = ANCHO - MARGEN_IZQ - MARGEN_DER
    alto_util = ALTO - MARGEN_SUP - MARGEN_INF
    max_workers = max(f.workers for f in filas)
    tope = max(max(f.ideal, f.maximo) for f in filas) * 1.1

    def x(workers: float) -> float:
        return MARGEN_IZQ + ancho_util * workers / max_workers

    def y(valor: float) -> float:
        return MARGEN_SUP + alto_util * (1 - valor / tope)

    def puntos(valores: list[tuple[float, float]]) -> str:
        return " ".join(f"{x(w):.1f},{y(v):.1f}" for w, v in valores)

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{ANCHO}" height="{ALTO}" '
        f'viewBox="0 0 {ANCHO} {ALTO}" font-family="sans-serif" font-size="12">',
        f'<rect width="{ANCHO}" height="{ALTO}" fill="white"/>',
        f'<text x="{ANCHO / 2}" y="28" text-anchor="middle" font-size="15" '
        f'font-weight="bold">{titulo}</text>',
        f'<line x1="{MARGEN_IZQ}" y1="{MARGEN_SUP}" x2="{MARGEN_IZQ}" y2="{ALTO - MARGEN_INF}" '
        'stroke="#333"/>',
        f'<line x1="{MARGEN_IZQ}" y1="{ALTO - MARGEN_INF}" x2="{ANCHO - MARGEN_DER}" '
        f'y2="{ALTO - MARGEN_INF}" stroke="#333"/>',
    ]
    for tic in range(5):
        valor = tope * tic / 4
        partes.append(
            f'<line x1="{MARGEN_IZQ}" y1="{y(valor):.1f}" x2="{ANCHO - MARGEN_DER}" '
            f'y2="{y(valor):.1f}" stroke="#ddd"/>'
            f'<text x="{MARGEN_IZQ - 8}" y="{y(valor) + 4:.1f}" text-anchor="end">'
            f"{valor:.0f}</text>"
        )
    for fila in filas:
        partes.append(
            f'<text x="{x(fila.workers):.1f}" y="{ALTO - MARGEN_INF + 20}" '
            f'text-anchor="middle">{fila.workers}</text>'
        )
    partes += [
        f'<text x="{MARGEN_IZQ + ancho_util / 2}" y="{ALTO - 15}" text-anchor="middle">'
        "workers (réplicas)</text>",
        f'<text x="18" y="{MARGEN_SUP + alto_util / 2}" text-anchor="middle" '
        f'transform="rotate(-90 18 {MARGEN_SUP + alto_util / 2})">mensajes/s</text>',
        f'<polyline fill="none" stroke="#999" stroke-dasharray="6 4" '
        f'points="{puntos([(f.workers, f.ideal) for f in filas])}"/>',
        f'<polyline fill="none" stroke="#1f6feb" stroke-width="2" '
        f'points="{puntos([(f.workers, f.media) for f in filas])}"/>',
    ]
    for fila in filas:  # barra mínimo-máximo y punto en la media
        partes.append(
            f'<line x1="{x(fila.workers):.1f}" y1="{y(fila.minimo):.1f}" '
            f'x2="{x(fila.workers):.1f}" y2="{y(fila.maximo):.1f}" stroke="#1f6feb"/>'
            f'<circle cx="{x(fila.workers):.1f}" cy="{y(fila.media):.1f}" r="5" fill="#1f6feb"/>'
            f'<text x="{x(fila.workers) + 9:.1f}" y="{y(fila.media) - 8:.1f}">'
            f"{fila.media:.0f}</text>"
        )
    leyenda_x = ANCHO - 200
    for desplazo, estilo, texto in (
        (8, 'stroke="#1f6feb" stroke-width="2"', "medido (media, mín–máx)"),
        (26, 'stroke="#999" stroke-dasharray="6 4"', "escalado lineal ideal"),
    ):
        linea_y = MARGEN_SUP + desplazo
        partes.append(
            f'<line x1="{leyenda_x}" y1="{linea_y}" x2="{leyenda_x + 30}" y2="{linea_y}" {estilo}/>'
            f'<text x="{leyenda_x + 36}" y="{linea_y + 4}">{texto}</text>'
        )
    partes.append("</svg>")
    return "\n".join(partes) + "\n"
