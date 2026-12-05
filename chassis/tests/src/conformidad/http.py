"""Cliente HTTP mínimo (solo biblioteca estándar) para consultar el servicio bajo prueba."""

import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field


class ConexionFallida(Exception):
    """El servicio no respondió: no se pudo conectar o se agotó el tiempo de espera."""


@dataclass(frozen=True)
class Respuesta:
    estado: int
    cabeceras: dict[str, str] = field(default_factory=dict)
    cuerpo: str = ""
    segundos: float = 0.0

    def cabecera(self, nombre: str) -> str:
        return self.cabeceras.get(nombre.lower(), "")


def obtener(url: str, cabeceras: dict[str, str] | None = None, timeout: float = 5.0) -> Respuesta:
    peticion = urllib.request.Request(url, headers=cabeceras or {}, method="GET")
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as r:
            estado, encabezados, datos = r.status, r.headers, r.read()
    except urllib.error.HTTPError as error:
        estado, encabezados, datos = error.code, error.headers, error.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
        raise ConexionFallida(f"{url}: {getattr(error, 'reason', error)}") from error
    segundos = time.perf_counter() - inicio
    return Respuesta(
        estado=estado,
        cabeceras={k.lower(): v for k, v in encabezados.items()},
        cuerpo=datos.decode("utf-8", errors="replace"),
        segundos=segundos,
    )
