"""Línea de comandos: python -m conformidad http://servicio:puerto [--logs archivo|-]."""

import argparse
import secrets
import sys

from conformidad.http import ConexionFallida, obtener
from conformidad.verificaciones import (
    Resultado,
    verificar_error,
    verificar_health,
    verificar_logs,
    verificar_metricas,
    verificar_ready,
    verificar_traceparent_generado,
    verificar_traceparent_reutilizado,
)

RUTA_INEXISTENTE = "/conformidad/ruta-inexistente"


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m conformidad",
        description="Prueba de conformidad del chasis ATED-Perú: comprueba que un servicio "
        "cumple los estándares de health, métricas, errores, trazabilidad y logs.",
    )
    parser.add_argument("url", help="URL base del servicio, p. ej. http://motor-coincidencias:8082")
    parser.add_argument(
        "--logs",
        metavar="ARCHIVO",
        help="archivo con los logs del servicio ('-' para leerlos de la entrada estándar)",
    )
    parser.add_argument(
        "--timeout", type=float, default=5.0, help="segundos de espera por petición (5)"
    )
    return parser.parse_args(argv)


def _verificar_servicio(url: str, timeout: float) -> list[Resultado]:
    trace_id = secrets.token_hex(16)
    traceparent = f"00-{trace_id}-{secrets.token_hex(8)}-01"
    health = obtener(f"{url}/health", timeout=timeout)
    ready = obtener(f"{url}/ready", timeout=timeout)
    error = obtener(f"{url}{RUTA_INEXISTENTE}", timeout=timeout)
    error_con_traza = obtener(
        f"{url}{RUTA_INEXISTENTE}", cabeceras={"traceparent": traceparent}, timeout=timeout
    )
    # /metrics al final, para que ya registre las peticiones anteriores.
    metricas = obtener(f"{url}/metrics", timeout=timeout)
    return [
        verificar_health(health),
        verificar_ready(ready),
        verificar_metricas(metricas),
        verificar_error(error),
        verificar_traceparent_generado(error),
        verificar_traceparent_reutilizado(error_con_traza, trace_id),
    ]


def _leer_logs(origen: str) -> list[str]:
    if origen == "-":
        return sys.stdin.read().splitlines()
    with open(origen, encoding="utf-8") as archivo:
        return archivo.read().splitlines()


def _salida_tolerante() -> None:
    """Evita UnicodeEncodeError en consolas sin UTF-8 (cp1252 en Windows)."""
    reconfigurar = getattr(sys.stdout, "reconfigure", None)
    if reconfigurar is not None:
        reconfigurar(errors="replace")


def main(argv: list[str] | None = None) -> int:
    args = _argumentos(argv)
    _salida_tolerante()
    url = args.url.rstrip("/")
    print(f"Prueba de conformidad del chasis · {url}")

    try:
        resultados = _verificar_servicio(url, args.timeout)
    except ConexionFallida as error:
        print(f"  [FALLA] conexión: el servicio no respondió ({error})")
        print("Resultado: NO CONFORME")
        return 1

    if args.logs:
        resultados.append(verificar_logs(_leer_logs(args.logs)))

    for r in resultados:
        print(f"  [{'OK' if r.ok else 'FALLA'}] {r.aspecto}: {r.detalle}")
    if not args.logs:
        print("  [OMITIDO] logs: usa --logs ARCHIVO (o --logs - para leer de stdin)")

    conformes = sum(r.ok for r in resultados)
    veredicto = "CONFORME" if conformes == len(resultados) else "NO CONFORME"
    print(f"Resultado: {conformes}/{len(resultados)} verificaciones correctas → {veredicto}")
    return 0 if veredicto == "CONFORME" else 1
