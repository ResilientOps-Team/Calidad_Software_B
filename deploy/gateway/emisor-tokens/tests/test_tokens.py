"""Pruebas de firma y verificación de los JWT de desarrollo."""

import pytest

from tokens import ROLES, TokenInvalido, emitir, verificar

SECRETO = "secreto-de-prueba"
AHORA = 1_800_000_000


def test_un_token_emitido_se_verifica_con_su_usuario_y_rol():
    token = emitir("ana", "funcionario", SECRETO, ttl=60, ahora=AHORA)

    identidad = verificar(token, SECRETO, ahora=AHORA + 1)

    assert identidad.usuario == "ana"
    assert identidad.rol == "funcionario"


@pytest.mark.parametrize("rol", ROLES)
def test_acepta_los_tres_roles_del_sistema(rol):
    token = emitir("ana", rol, SECRETO, ttl=60, ahora=AHORA)
    assert verificar(token, SECRETO, ahora=AHORA).rol == rol


def test_rechaza_emitir_un_rol_desconocido():
    with pytest.raises(ValueError, match="Rol desconocido"):
        emitir("ana", "admin", SECRETO, ttl=60)


def test_rechaza_emitir_sin_usuario():
    with pytest.raises(ValueError, match="usuario"):
        emitir("  ", "operador", SECRETO, ttl=60)


def test_rechaza_un_token_expirado():
    token = emitir("ana", "operador", SECRETO, ttl=60, ahora=AHORA)
    with pytest.raises(TokenInvalido, match="expiró"):
        verificar(token, SECRETO, ahora=AHORA + 61)


def test_rechaza_un_token_firmado_con_otro_secreto():
    token = emitir("ana", "operador", "otro-secreto", ttl=60, ahora=AHORA)
    with pytest.raises(TokenInvalido, match="Firma"):
        verificar(token, SECRETO, ahora=AHORA)


def test_rechaza_un_token_con_la_carga_alterada():
    cabecera, _, firma = emitir("ana", "operador", SECRETO, ttl=60, ahora=AHORA).split(".")
    falsa = emitir("ana", "autoridad", "otro", ttl=60, ahora=AHORA).split(".")[1]
    with pytest.raises(TokenInvalido, match="Firma"):
        verificar(f"{cabecera}.{falsa}.{firma}", SECRETO, ahora=AHORA)


@pytest.mark.parametrize("basura", ["", "abc", "a.b", "a.b.c", "x.y.z.w"])
def test_rechaza_textos_que_no_son_jwt(basura):
    with pytest.raises(TokenInvalido):
        verificar(basura, SECRETO, ahora=AHORA)
