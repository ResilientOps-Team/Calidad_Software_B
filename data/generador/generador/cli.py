"""Uso: python -m generador --personas 100000 --duplicados 15%"""

from __future__ import annotations

import argparse
import math
import time
from collections.abc import Sequence
from pathlib import Path

from generador.fuentes import FUENTES
from generador.generacion import ARCHIVO_RESUMEN, CARPETA_VERDAD, Parametros, generar


def porcentaje(texto: str) -> float:
    """'15%' o '15' → 0.15. Siempre se interpreta como porcentaje entre 0 y 100."""
    try:
        valor = float(texto.strip().removesuffix("%").strip())
    except ValueError:
        raise argparse.ArgumentTypeError(f"porcentaje inválido: {texto!r}") from None
    if not math.isfinite(valor) or not 0 <= valor <= 100:
        raise argparse.ArgumentTypeError(f"el porcentaje debe estar entre 0 y 100: {texto!r}")
    return valor / 100


def entero_positivo(texto: str) -> int:
    try:
        valor = int(texto)
    except ValueError:
        raise argparse.ArgumentTypeError(f"no es un entero: {texto!r}") from None
    if valor < 1:
        raise argparse.ArgumentTypeError(f"debe ser mayor que 0: {texto!r}")
    return valor


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m generador",
        description=(
            "Genera 3 CSV de 'ministerios' (MINSA, MINAGRI, PRODUCE) con formatos distintos y "
            "errores intencionales, más la verdad para medir la deduplicación."
        ),
    )
    parser.add_argument("--personas", type=entero_positivo, required=True,
                        help="personas distintas a generar")
    parser.add_argument("--duplicados", type=porcentaje, default=0.15,
                        help="porcentaje de personas con más de un registro (por defecto 15%%)")
    parser.add_argument("--semilla", type=int, default=2026,
                        help="semilla aleatoria; la misma semilla genera los mismos archivos")
    parser.add_argument("--salida", type=Path, default=Path("salida"),
                        help="carpeta de salida (por defecto ./salida)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    inicio = time.perf_counter()
    resumen = generar(Parametros(
        personas=args.personas, duplicados=args.duplicados, salida=args.salida,
        semilla=args.semilla,
    ))
    segundos = time.perf_counter() - inicio

    print(f"{resumen.personas} personas, {resumen.personas_con_duplicado} con duplicado "
          f"({resumen.duplicados_porcentaje:g} %), {resumen.registros_totales} registros "
          f"en {segundos:.1f} s, semilla {resumen.semilla}")
    for fuente in FUENTES:
        print(f"  {args.salida / fuente.archivo}: {resumen.registros_por_fuente[fuente.nombre]}")
    print(f"  {args.salida / CARPETA_VERDAD}: personas.csv, registros.csv")
    print(f"  {args.salida / ARCHIVO_RESUMEN}")
    return 0
