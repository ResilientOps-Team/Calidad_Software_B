"""Validación de JWT: cada motivo de rechazo, con tokens como los del emisor del gateway."""

from __future__ import annotations

import base64
import json
from typing import Any

import pytest

from ated_chasis import ROLES, TokenInvalido, Usuario, emitir_jwt, verificar_jwt
from ated_chasis.seguridad import _firma, token_de_cabecera

SECRETO = "secreto"
AHORA = 1_800_000_000


def b64(datos: Any) -> str:
    crudo = datos if isinstance(datos, bytes) else json.dumps(datos).encode()
    return base64.urlsafe_b64encode(crudo).rstrip(b"=").decode()


def firmado(cabecera: Any, carga: Any, secreto: str = SECRETO) -> str:
    sin_firma = f"{b64(cabecera)}.{b64(carga)}"
    return f"{sin_firma}.{_firma(sin_firma, secreto)}"


CARGA_VALIDA = {"iss": "ated-dev", "sub": "ana", "rol": "operador", "iat": AHORA,
                "exp": AHORA + 60}


class TestValido:
    @pytest.mark.parametrize("rol", ROLES)
    def test_ida_y_vuelta(self, rol: str) -> None:
        token = emitir_jwt(" ana ", rol, SECRETO, ahora=AHORA)

        assert verificar_jwt(token, SECRETO, ahora=AHORA) == Usuario(id="ana", rol=rol)

    def test_formato_del_emisor_del_gateway(self) -> None:
        cabecera, carga, _ = emitir_jwt("ana", "autoridad", SECRETO, ttl=300,
                                        ahora=AHORA).split(".")

        assert json.loads(base64.urlsafe_b64decode(cabecera + "==")) == {"alg": "HS256",
                                                                         "typ": "JWT"}
        assert json.loads(base64.urlsafe_b64decode(carga + "==")) == {
            "iss": "ated-dev", "sub": "ana", "rol": "autoridad", "iat": AHORA,
            "exp": AHORA + 300}

    def test_emisor_configurable(self) -> None:
        token = emitir_jwt("ana", "operador", SECRETO, emisor="otro", ahora=AHORA)

        assert verificar_jwt(token, SECRETO, emisor="otro", ahora=AHORA).id == "ana"
        with pytest.raises(TokenInvalido, match="Emisor"):
            verificar_jwt(token, SECRETO, ahora=AHORA)


class TestRechazos:
    @pytest.mark.parametrize(
        ("token", "motivo"),
        [
            ("a.b", "formato"),
            ("a.b.c.d", "formato"),
            ("%%%.e30.x", "decodificar"),
            (f"{b64(b'no-json')}.{b64(CARGA_VALIDA)}.x", "decodificar"),
            (f"{b64([1])}.{b64(CARGA_VALIDA)}.x", "decodificar"),  # JSON que no es objeto
            (firmado({"alg": "none"}, CARGA_VALIDA), "Algoritmo"),
            (firmado({"alg": "HS512"}, CARGA_VALIDA), "Algoritmo"),
            (firmado({"alg": "HS256"}, CARGA_VALIDA, "otro-secreto"), "Firma"),
            (firmado({"alg": "HS256"}, {**CARGA_VALIDA, "iss": "x"}), "Emisor"),
            (firmado({"alg": "HS256"}, {**CARGA_VALIDA, "exp": AHORA}), "expiró"),
            (firmado({"alg": "HS256"}, {**CARGA_VALIDA, "exp": str(AHORA + 60)}), "expiró"),
            (firmado({"alg": "HS256"}, {**CARGA_VALIDA, "exp": True}), "expiró"),
            (firmado({"alg": "HS256"}, {k: v for k, v in CARGA_VALIDA.items() if k != "exp"}),
             "expiró"),
            (firmado({"alg": "HS256"}, {**CARGA_VALIDA, "rol": "admin"}), "Rol"),
            (firmado({"alg": "HS256"}, {**CARGA_VALIDA, "sub": " "}), "usuario"),
            (firmado({"alg": "HS256"}, {**CARGA_VALIDA, "sub": 7}), "usuario"),
        ],
    )
    def test_motivo_del_rechazo(self, token: str, motivo: str) -> None:
        with pytest.raises(TokenInvalido, match=motivo):
            verificar_jwt(token, SECRETO, ahora=AHORA)

    def test_firma_con_texto_no_ascii(self) -> None:
        cabecera, carga, _ = emitir_jwt("ana", "operador", SECRETO, ahora=AHORA).split(".")

        with pytest.raises(TokenInvalido, match="Firma"):
            verificar_jwt(f"{cabecera}.{carga}.ñandú", SECRETO, ahora=AHORA)

    def test_cambiar_la_carga_invalida_la_firma(self) -> None:
        cabecera, _, firma = emitir_jwt("ana", "operador", SECRETO, ahora=AHORA).split(".")
        carga = b64({**CARGA_VALIDA, "rol": "autoridad"})

        with pytest.raises(TokenInvalido, match="Firma"):
            verificar_jwt(f"{cabecera}.{carga}.{firma}", SECRETO, ahora=AHORA)


class TestCabecera:
    @pytest.mark.parametrize("valor", ["Bearer abc", "bearer abc", "  BEARER   abc  "])
    def test_extrae_el_token(self, valor: str) -> None:
        assert token_de_cabecera(valor) == "abc"

    @pytest.mark.parametrize("valor", [None, "", "Bearer", "Bearer   ", "Basic abc", "abc"])
    def test_sin_token(self, valor: str | None) -> None:
        with pytest.raises(TokenInvalido, match="Authorization"):
            token_de_cabecera(valor)


class TestEmitir:
    def test_usuario_vacio(self) -> None:
        with pytest.raises(ValueError, match="usuario"):
            emitir_jwt("  ", "operador", SECRETO)

    def test_rol_desconocido(self) -> None:
        with pytest.raises(ValueError, match="Rol desconocido"):
            emitir_jwt("ana", "admin", SECRETO)
