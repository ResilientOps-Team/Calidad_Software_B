"""Firma y verificación de JWT HS256 solo con la biblioteca estándar.

Es un emisor de tokens de DESARROLLO (PLT-15): no reemplaza a un proveedor de identidad real.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

ROLES = ("operador", "funcionario", "autoridad")
EMISOR = "ated-dev"


class TokenInvalido(Exception):
    """El token no se puede aceptar; el mensaje explica por qué."""


@dataclass(frozen=True)
class Identidad:
    usuario: str
    rol: str


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def _desde_b64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def _firma(mensaje: str, secreto: str) -> str:
    return _b64(hmac.new(secreto.encode(), mensaje.encode("ascii"), hashlib.sha256).digest())


def emitir(usuario: str, rol: str, secreto: str, ttl: int, ahora: float | None = None) -> str:
    if not usuario or not usuario.strip():
        raise ValueError("El usuario no puede estar vacío")
    if rol not in ROLES:
        raise ValueError(f"Rol desconocido: {rol}. Roles válidos: {', '.join(ROLES)}")
    emitido = int(ahora if ahora is not None else time.time())
    cabecera = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    carga = _b64(
        json.dumps(
            {"iss": EMISOR, "sub": usuario.strip(), "rol": rol, "iat": emitido, "exp": emitido + ttl},
            separators=(",", ":"),
        ).encode()
    )
    sin_firma = f"{cabecera}.{carga}"
    return f"{sin_firma}.{_firma(sin_firma, secreto)}"


def verificar(token: str, secreto: str, ahora: float | None = None) -> Identidad:
    partes = token.split(".")
    if len(partes) != 3:
        raise TokenInvalido("El token no tiene el formato de un JWT")
    cabecera_b64, carga_b64, firma = partes
    try:
        cabecera = json.loads(_desde_b64(cabecera_b64))
        carga = json.loads(_desde_b64(carga_b64))
    except (ValueError, UnicodeDecodeError) as error:
        raise TokenInvalido("El token no se puede decodificar") from error
    if cabecera.get("alg") != "HS256":
        raise TokenInvalido("Algoritmo no permitido")
    if not hmac.compare_digest(firma, _firma(f"{cabecera_b64}.{carga_b64}", secreto)):
        raise TokenInvalido("Firma inválida")
    if carga.get("iss") != EMISOR:
        raise TokenInvalido("Emisor desconocido")
    momento = ahora if ahora is not None else time.time()
    if not isinstance(carga.get("exp"), int) or carga["exp"] <= momento:
        raise TokenInvalido("El token expiró")
    if carga.get("rol") not in ROLES:
        raise TokenInvalido("Rol no permitido")
    if not carga.get("sub"):
        raise TokenInvalido("El token no indica el usuario")
    return Identidad(usuario=carga["sub"], rol=carga["rol"])
