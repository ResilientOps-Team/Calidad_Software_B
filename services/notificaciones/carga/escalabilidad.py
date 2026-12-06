"""Experimento de escalabilidad (EVT-17): mensajes/s de una campaña con 1, 3 y 5 workers.

Usa RabbitMQ y CockroachDB reales y workers como procesos aparte. Para cada configuración:

1. arranca N workers y espera a que estén listos (así ninguno llega tarde al reparto);
2. crea una campaña con M destinatarios (un mensaje cada uno);
3. espera a que se complete y calcula mensajes/s con los tiempos que guarda la propia campaña
   (`iniciada_en` → `finalizada_en`), sin contar el arranque de Python.

Uso, desde `services/notificaciones` (ver `carga/README.md`):

    python -m carga.escalabilidad --workers 1 3 5 --repeticiones 3 --mensajes 500 --latencia-ms 50
"""

from __future__ import annotations

import argparse
import os
import platform
import subprocess  # noqa: S404
import sys
import time
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from application.casos_uso import COLA_ENVIOS, CrearCampana  # noqa: E402
from carga.informe import a_csv, a_svg, resumir  # noqa: E402
from domain.campana import Campana, CriteriosSegmentacion, EstadoCampana  # noqa: E402
from infrastructure.cola_rabbitmq import ColaRabbitMQ  # noqa: E402
from infrastructure.padron_memoria import PadronEnMemoria, ProductorMemoria  # noqa: E402
from infrastructure.repositorio_cockroach import RepositorioCampanasCockroach  # noqa: E402

RABBITMQ_POR_DEFECTO = "amqp://ated:ated-dev@localhost:5672/"
BASE_POR_DEFECTO = "postgresql://notificaciones@localhost:26257/notificaciones?sslmode=disable"
PUERTO_BASE = 29100  # un puerto de /metrics por worker


@dataclass(frozen=True)
class Medida:
    workers: int
    repeticion: int
    mensajes_por_s: float
    publicacion_s: float  # lo que tardó la API en encolar todos los mensajes


def _padron(mensajes: int) -> PadronEnMemoria:
    return PadronEnMemoria(
        [ProductorMemoria(f"P-{i}", "fresa", "PUNO", f"p{i}@ejemplo.pe") for i in range(mensajes)]
    )


def _esperar_listo(puerto: int, limite: float = 30.0) -> None:
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{puerto}/metrics", timeout=1).close()  # noqa: S310
            return
        except OSError:
            time.sleep(0.2)
    raise TimeoutError(f"el worker del puerto {puerto} no arrancó en {limite:.0f} s")


def _arrancar_workers(cantidad: int, entorno: dict[str, str]) -> list[subprocess.Popen[bytes]]:
    procesos = [
        subprocess.Popen(  # noqa: S603
            [sys.executable, "-m", "worker"],
            cwd=RAIZ / "src",
            env={**os.environ, **entorno, "ATED_METRICS_PORT": str(PUERTO_BASE + i)},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for i in range(cantidad)
    ]
    for i in range(cantidad):
        _esperar_listo(PUERTO_BASE + i)
    return procesos


def _detener(procesos: Sequence[subprocess.Popen[bytes]]) -> None:
    for proceso in procesos:
        proceso.terminate()
    for proceso in procesos:
        try:
            proceso.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proceso.kill()


def _esperar_fin(repo: RepositorioCampanasCockroach, campana_id: UUID, limite: float) -> Campana:
    fin = time.monotonic() + limite
    while time.monotonic() < fin:
        campana = repo.obtener(campana_id)
        if campana.estado in (EstadoCampana.COMPLETADA, EstadoCampana.FALLIDA):
            return campana
        time.sleep(0.2)
    raise TimeoutError(f"la campaña {campana_id} no terminó en {limite:.0f} s")


def _medir(
    workers: int, repeticion: int, args: argparse.Namespace, cola: ColaRabbitMQ,
    repo: RepositorioCampanasCockroach,
) -> Medida:
    if cola.profundidad(COLA_ENVIOS) != 0:
        raise RuntimeError("la cola no está vacía: hay mensajes de otra ejecución; límpiela antes")
    entorno = {
        "ATED_COLA": "rabbitmq",
        "ATED_REPOSITORIO": "cockroach",
        "ATED_RABBITMQ_URL": args.rabbitmq_url,
        "ATED_DATABASE_URL": args.db_url,
        "ATED_SMTP_LATENCIA_MS": str(args.latencia_ms),
    }
    procesos = _arrancar_workers(workers, entorno)
    try:
        inicio = time.perf_counter()
        campana = CrearCampana(_padron(args.mensajes), cola, repo).ejecutar(
            nombre=f"escalabilidad-{workers}w-{repeticion}",
            plantilla="hola",
            criterios=CriteriosSegmentacion(cultivo="fresa", regiones=("PUNO",)),
            trace_id="escalabilidad",
        )
        publicacion = time.perf_counter() - inicio
        final = _esperar_fin(repo, campana.id, limite=args.limite)
    finally:
        _detener(procesos)
    if final.enviados != final.total or final.fallidos:
        raise RuntimeError(
            f"campaña incompleta: {final.enviados}/{final.total}, {final.fallidos} fallidos"
        )
    assert final.iniciada_en is not None and final.finalizada_en is not None  # noqa: S101
    duracion = (final.finalizada_en - final.iniciada_en).total_seconds()
    return Medida(workers, repeticion, final.total / duracion, publicacion)


def _argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workers", type=int, nargs="+", default=[1, 3, 5])
    parser.add_argument("--repeticiones", type=int, default=3)
    parser.add_argument("--mensajes", type=int, default=500, help="destinatarios por campaña")
    parser.add_argument("--latencia-ms", type=int, default=50, help="latencia simulada del envío")
    parser.add_argument("--limite", type=float, default=300.0, help="segundos máximos por corrida")
    parser.add_argument("--salida", type=Path, default=RAIZ / "carga" / "resultados")
    parser.add_argument(
        "--rabbitmq-url", default=os.getenv("ATED_RABBITMQ_URL", RABBITMQ_POR_DEFECTO)
    )
    parser.add_argument("--db-url", default=os.getenv("ATED_DATABASE_URL", BASE_POR_DEFECTO))
    return parser.parse_args()


def main() -> None:
    args = _argumentos()
    cola, repo = ColaRabbitMQ(args.rabbitmq_url), RepositorioCampanasCockroach(args.db_url)
    medidas: list[Medida] = []
    try:
        for repeticion in range(1, args.repeticiones + 1):
            for workers in args.workers:
                medida = _medir(workers, repeticion, args, cola, repo)
                medidas.append(medida)
                print(  # noqa: T201
                    f"{workers} worker(s), repetición {repeticion}: "
                    f"{medida.mensajes_por_s:6.1f} mensajes/s "
                    f"(encolar {args.mensajes} mensajes tardó {medida.publicacion_s:.2f} s)",
                    flush=True,
                )
    finally:
        repo.cerrar()

    por_workers: dict[int, list[float]] = {}
    for medida in medidas:
        por_workers.setdefault(medida.workers, []).append(medida.mensajes_por_s)
    filas = resumir(por_workers)
    titulo = f"Mensajes/s vs. workers ({args.mensajes} mensajes, {args.latencia_ms} ms por envío)"
    args.salida.mkdir(parents=True, exist_ok=True)
    (args.salida / "escalabilidad.csv").write_text(a_csv(filas), encoding="utf-8")
    (args.salida / "escalabilidad.svg").write_text(a_svg(filas, titulo=titulo), encoding="utf-8")
    crudo = ["workers,repeticion,mensajes_por_s,encolado_s"] + [
        f"{m.workers},{m.repeticion},{m.mensajes_por_s:.2f},{m.publicacion_s:.2f}"
        for m in medidas
    ]
    medidas_csv = args.salida / "escalabilidad-medidas.csv"
    medidas_csv.write_text("\n".join(crudo) + "\n", encoding="utf-8")
    print(f"\n{titulo}\n{a_csv(filas)}")  # noqa: T201
    print(f"Equipo: {platform.platform()}, {os.cpu_count()} CPU lógicas")  # noqa: T201


if __name__ == "__main__":
    main()
