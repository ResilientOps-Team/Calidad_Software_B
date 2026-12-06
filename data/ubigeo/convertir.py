"""Convierte el catálogo de ubigeos del INEI (fuente/) en ubigeo_distritos.csv (UTF-8).

    python convertir.py              # regenera ubigeo_distritos.csv
    python convertir.py --verificar  # valida la fuente y que el CSV esté al día (para CI)

No cambia ningún nombre. Solo separa la marca de nota al pie (" /1") de la capital legal en
su propia columna.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from collections.abc import Sequence
from dataclasses import astuple, dataclass
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
FUENTE = CARPETA / "fuente" / "UBIGEODISTRITOS.csv"
DESTINO = CARPETA / "ubigeo_distritos.csv"

# Exportación a CSV del XLSX publicado por el INEI: Excel en Windows (cp1252, ";" y CRLF).
CODIFICACION_FUENTE = "cp1252"
CABECERA_FUENTE = ("IDDIST", "NOMBDEP", "NOMBPROV", "NOMBDIST", "NOM_CAPITAL (LEGAL)")
CABECERA = ("ubigeo", "departamento", "provincia", "distrito", "capital_legal", "nota_capital")

# Totales de la división político-administrativa que publica el INEI en este archivo.
DEPARTAMENTOS = 25
PROVINCIAS = 196
DISTRITOS = 1874

_NOTA = re.compile(r"^(?P<capital>.*?)\s*/(?P<nota>\d+)$")
_UBIGEO = re.compile(r"^\d{6}$")


@dataclass(frozen=True)
class Distrito:
    ubigeo: str
    departamento: str
    provincia: str
    distrito: str
    capital_legal: str
    nota_capital: str


class FuenteInvalida(ValueError):
    pass


def leer_fuente(ruta: Path = FUENTE) -> list[Distrito]:
    with ruta.open(encoding=CODIFICACION_FUENTE, newline="") as f:
        filas = list(csv.reader(f, delimiter=";"))
    if not filas or tuple(filas[0]) != CABECERA_FUENTE:
        raise FuenteInvalida(f"cabecera inesperada: {filas[0] if filas else 'archivo vacío'}")
    distritos = []
    for numero, fila in enumerate(filas[1:], start=2):
        if len(fila) != len(CABECERA_FUENTE):
            raise FuenteInvalida(f"línea {numero}: {len(fila)} columnas")
        ubigeo, departamento, provincia, distrito, capital = fila
        nota = _NOTA.match(capital)
        distritos.append(Distrito(
            ubigeo=ubigeo,
            departamento=departamento,
            provincia=provincia,
            distrito=distrito,
            capital_legal=nota["capital"] if nota else capital,
            nota_capital=nota["nota"] if nota else "",
        ))
    return distritos


def validar(distritos: Sequence[Distrito]) -> list[str]:
    """Devuelve los problemas encontrados; una lista vacía significa que el catálogo es válido."""
    problemas: list[str] = []
    codigos = [d.ubigeo for d in distritos]
    problemas += [f"ubigeo inválido: {c!r}" for c in codigos if not _UBIGEO.match(c)]
    if len(set(codigos)) != len(codigos):
        problemas.append("hay ubigeos repetidos")
    if codigos != sorted(codigos):
        problemas.append("los ubigeos no están ordenados")
    for d in distritos:
        campos = (d.departamento, d.provincia, d.distrito, d.capital_legal)
        if any(not c or c != c.strip() or "  " in c for c in campos):
            problemas.append(f"{d.ubigeo}: nombre vacío o con espacios de más")

    for nivel, largo, nombre in (("departamento", 2, "departamento"),
                                 ("provincia", 4, "provincia")):
        nombres: dict[str, set[str]] = {}
        for d in distritos:
            nombres.setdefault(d.ubigeo[:largo], set()).add(getattr(d, nombre))
        problemas += [f"{nivel} {c} con varios nombres: {sorted(n)}"
                      for c, n in nombres.items() if len(n) > 1]

    totales = (
        ("departamentos", len({c[:2] for c in codigos}), DEPARTAMENTOS),
        ("provincias", len({c[:4] for c in codigos}), PROVINCIAS),
        ("distritos", len(codigos), DISTRITOS),
    )
    problemas += [f"se esperaban {esperado} {nivel} y hay {real}"
                  for nivel, real, esperado in totales if real != esperado]
    return problemas


def a_csv(distritos: Sequence[Distrito]) -> str:
    salida = io.StringIO()
    escritor = csv.writer(salida, lineterminator="\n")
    escritor.writerow(CABECERA)
    escritor.writerows(astuple(d) for d in distritos)
    return salida.getvalue()


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--verificar", action="store_true",
        help="no escribe nada: falla si la fuente es inválida o el CSV no está al día",
    )
    args = parser.parse_args(argv)

    distritos = leer_fuente(FUENTE)
    problemas = validar(distritos)
    for problema in problemas:
        print(f"ERROR: {problema}", file=sys.stderr)
    if problemas:
        return 1

    contenido = a_csv(distritos)
    if args.verificar:
        if not DESTINO.exists() or DESTINO.read_text(encoding="utf-8") != contenido:
            print(f"ERROR: {DESTINO.name} no está al día; ejecuta python convertir.py",
                  file=sys.stderr)
            return 1
        print(f"OK: {len(distritos)} distritos; {DESTINO.name} al día")
        return 0

    DESTINO.write_bytes(contenido.encode("utf-8"))
    print(f"{DESTINO.name}: {len(distritos)} distritos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
