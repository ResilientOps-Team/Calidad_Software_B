"""Arma los 3 CSV de ministerios, la verdad (qué registro es de qué persona) y un resumen."""

from __future__ import annotations

import csv
import json
import random
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

from generador.errores import Registro, TipoError, aplicar_errores
from generador.fuentes import FUENTES, Fuente
from generador.personas import Persona, generar_personas

# De las personas duplicadas, cuántas copias extra tienen y con qué probabilidad.
COPIAS_EXTRA: tuple[tuple[int, float], ...] = ((1, 0.8), (2, 0.2))
# Probabilidad de que una copia extra quede en la misma fuente (duplicado dentro del ministerio).
PROBABILIDAD_MISMA_FUENTE = 0.10

CARPETA_VERDAD = "verdad"
ARCHIVO_RESUMEN = "resumen.json"


@dataclass(frozen=True)
class Parametros:
    personas: int
    duplicados: float  # fracción de personas con más de un registro, en [0, 1]
    salida: Path
    semilla: int = 2026

    def __post_init__(self) -> None:
        if self.personas < 1:
            raise ValueError("debe haber al menos una persona")
        if not 0 <= self.duplicados <= 1:
            raise ValueError("la fracción de duplicados debe estar entre 0 y 1")


@dataclass
class Resumen:
    semilla: int
    personas: int
    duplicados_porcentaje: float
    personas_con_duplicado: int
    registros_totales: int = 0
    registros_por_fuente: dict[str, int] = field(default_factory=dict)
    errores: dict[str, int] = field(default_factory=dict)


def generar(parametros: Parametros) -> Resumen:
    rng = random.Random(parametros.semilla)
    personas = generar_personas(parametros.personas, rng)
    duplicadas = rng.sample(range(len(personas)), round(len(personas) * parametros.duplicados))
    asignacion = _asignar_fuentes(len(personas), duplicadas, rng)

    resumen = Resumen(
        semilla=parametros.semilla,
        personas=parametros.personas,
        duplicados_porcentaje=round(parametros.duplicados * 100, 4),
        personas_con_duplicado=len(duplicadas),
    )
    errores: Counter[TipoError] = Counter()
    carpeta_verdad = parametros.salida / CARPETA_VERDAD
    carpeta_verdad.mkdir(parents=True, exist_ok=True)
    _escribir_personas(carpeta_verdad / "personas.csv", personas)

    with (carpeta_verdad / "registros.csv").open("w", encoding="utf-8", newline="") as f:
        verdad = csv.writer(f, lineterminator="\n")
        verdad.writerow(("fuente", "id_registro", "persona_id", "errores"))
        for fuente in FUENTES:
            indices = asignacion[fuente.nombre]
            rng.shuffle(indices)  # que los duplicados no queden contiguos
            _escribir_fuente(
                parametros.salida, fuente, [personas[i] for i in indices], rng,
                verdad.writerow, errores,
            )
            resumen.registros_por_fuente[fuente.nombre] = len(indices)

    resumen.registros_totales = sum(resumen.registros_por_fuente.values())
    resumen.errores = {tipo.value: errores[tipo] for tipo in TipoError}
    (parametros.salida / ARCHIVO_RESUMEN).write_text(
        json.dumps(asdict(resumen), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return resumen


def _asignar_fuentes(
    cantidad: int, duplicadas: list[int], rng: random.Random
) -> dict[str, list[int]]:
    """Devuelve, por fuente, los índices de las personas que tienen un registro en ella."""
    nombres = [f.nombre for f in FUENTES]
    pesos = [f.peso for f in FUENTES]
    asignacion: dict[str, list[int]] = {n: [] for n in nombres}
    principal = rng.choices(nombres, weights=pesos, k=cantidad)
    for indice, fuente in enumerate(principal):
        asignacion[fuente].append(indice)

    copias, prob_copias = zip(*COPIAS_EXTRA, strict=True)
    for indice in sorted(duplicadas):
        usadas = [principal[indice]]
        for _ in range(rng.choices(copias, weights=prob_copias)[0]):
            libres = [n for n in nombres if n not in usadas]
            if not libres or rng.random() < PROBABILIDAD_MISMA_FUENTE:
                destino = rng.choice(usadas)
            else:
                destino = rng.choices(libres, weights=[pesos[nombres.index(n)] for n in libres])[0]
            usadas.append(destino)
            asignacion[destino].append(indice)
    return asignacion


def _escribir_fuente(
    salida: Path,
    fuente: Fuente,
    personas: list[Persona],
    rng: random.Random,
    anotar_verdad: Callable[[Iterable[str]], object],
    errores: Counter[TipoError],
) -> None:
    with (salida / fuente.archivo).open("w", encoding=fuente.codificacion, newline="") as f:
        escritor = csv.writer(f, delimiter=fuente.delimitador, lineterminator=fuente.fin_de_linea)
        escritor.writerow(fuente.cabecera)
        for numero, persona in enumerate(personas, start=1):
            id_registro = fuente.id_registro(numero)
            registro = Registro.desde(persona)
            aplicados = aplicar_errores(registro, fuente.errores, rng)
            errores.update(aplicados)
            escritor.writerow(fuente.formatear(id_registro, registro, persona))
            anotar_verdad((fuente.nombre, id_registro, persona.id, "|".join(aplicados)))


def _escribir_personas(ruta: Path, personas: list[Persona]) -> None:
    with ruta.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.writer(f, lineterminator="\n")
        escritor.writerow((
            "persona_id", "dni", "nombres", "apellido_paterno", "apellido_materno",
            "fecha_nacimiento", "sexo", "ubigeo", "celular", "correo", "cultivo", "hectareas",
            "actividad",
        ))
        for p in personas:
            escritor.writerow((
                p.id, p.dni, p.nombres, p.apellido_paterno, p.apellido_materno,
                p.fecha_nacimiento.isoformat(), p.sexo, p.ubigeo.codigo, p.celular, p.correo,
                p.cultivo, f"{p.hectareas:.2f}", p.actividad,
            ))
