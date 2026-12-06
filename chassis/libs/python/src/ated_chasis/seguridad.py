"""Validación de JWT HS256 con el formato del emisor de tokens del gateway (PLT-15).

Claims: `iss` (emisor), `sub` (usuario), `rol` (uno de ROLES), `iat` y `exp`. Usa solo la
biblioteca estándar, igual que el emisor (`deploy/gateway/emisor-tokens/src/tokens.py`).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

from ated_chasis.config import EMISOR_JWT_POR_DEFECTO

ROLES = ("operador", "funcionario", "autoridad")


class TokenInvalido(Exception):
    """El token no se puede aceptar; el mensaje explica por qué, sin revelar el secreto."""


@dataclass(frozen=True)
class Usuario:
    id: str
    rol: str


def _b64(datos: bytes) -> str:
    return base64.urlsafe_b64encode(datos).rstrip(b"=").decode("ascii")


def _desde_b64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def _firma(mensaje: str, secreto: str) -> str:
    return _b64(hmac.new(secreto.encode(), mensaje.encode("ascii"), hashlib.sha256).digest())


def token_de_cabecera(autorizacion: str | None) -> str:
    """El token de `Authorization: Bearer <token>` (el esquema no distingue mayúsculas)."""
    esquema, _, token = (autorizacion or "").strip().partition(" ")
    if esquema.lower() != "bearer" or not token.strip():
        raise TokenInvalido("Falta la cabecera Authorization: Bearer <token>")
    return token.strip()


def verificar_jwt(
    token: str,
    secreto: str,
    *,
    emisor: str = EMISOR_JWT_POR_DEFECTO,
    ahora: float | None = None,
) -> Usuario:
    partes = token.split(".")
    if len(partes) != 3:
        raise TokenInvalido("El token no tiene el formato de un JWT")
    cabecera_b64, carga_b64, firma = partes
    try:
        cabecera = json.loads(_desde_b64(cabecera_b64))
        carga = json.loads(_desde_b64(carga_b64))
        firma_esperada = _firma(f"{cabecera_b64}.{carga_b64}", secreto)
    except (ValueError, UnicodeError) as error:
        raise TokenInvalido("El token no se puede decodificar") from error
    if not isinstance(cabecera, dict) or not isinstance(carga, dict):
        raise TokenInvalido("El token no se puede decodificar")
    # Solo HS256: rechaza "none" y cualquier cambio de algoritmo.
    if cabecera.get("alg") != "HS256":
        raise TokenInvalido("Algoritmo no permitido")
    # compare_digest lanza TypeError con texto no ASCII: eso también es una firma inválida.
    if not firma.isascii() or not hmac.compare_digest(firma, firma_esperada):
        raise TokenInvalido("Firma inválida")
    if carga.get("iss") != emisor:
        raise TokenInvalido("Emisor desconocido")
    exp = carga.get("exp")
    momento = time.time() if ahora is None else ahora
    if not isinstance(exp, int) or isinstance(exp, bool) or exp <= momento:
        raise TokenInvalido("El token expiró")
    if carga.get("rol") not in ROLES:
        raise TokenInvalido("Rol no permitido")
    if not isinstance(carga.get("sub"), str) or not carga["sub"].strip():
        raise TokenInvalido("El token no indica el usuario")
    return Usuario(id=carga["sub"], rol=carga["rol"])


def emitir_jwt(
    usuario: str,
    rol: str,
    secreto: str,
    *,
    ttl: int = 3600,
    emisor: str = EMISOR_JWT_POR_DEFECTO,
    ahora: float | None = None,
) -> str:
    """Emite un token como el del gateway. Solo para pruebas y desarrollo local."""
    if not usuario.strip():
        raise ValueError("El usuario no puede estar vacío")
    if rol not in ROLES:
        raise ValueError(f"Rol desconocido: {rol}. Roles válidos: {', '.join(ROLES)}")
    emitido = int(time.time() if ahora is None else ahora)
    cabecera = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    carga = _b64(
        json.dumps(
            {"iss": emisor, "sub": usuario.strip(), "rol": rol, "iat": emitido,
             "exp": emitido + ttl},
            separators=(",", ":"),
        ).encode()
    )
    sin_firma = f"{cabecera}.{carga}"
    return f"{sin_firma}.{_firma(sin_firma, secreto)}"
