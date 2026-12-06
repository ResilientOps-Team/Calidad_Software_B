from __future__ import annotations

import pytest

from infrastructure.circuit_breaker import CircuitBreaker, CircuitoAbierto


class Reloj:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def _falla() -> None:
    raise ConnectionError


def test_se_abre_tras_5_fallos_consecutivos() -> None:
    cb = CircuitBreaker(umbral=5, reloj=Reloj())
    for _ in range(5):
        with pytest.raises(ConnectionError):
            cb.llamar(_falla)

    assert cb.abierto is True
    with pytest.raises(CircuitoAbierto):
        cb.llamar(lambda: 1)


def test_un_exito_reinicia_la_cuenta() -> None:
    cb = CircuitBreaker(umbral=3, reloj=Reloj())
    for _ in range(2):
        with pytest.raises(ConnectionError):
            cb.llamar(_falla)
    assert cb.llamar(lambda: "ok") == "ok"
    for _ in range(2):
        with pytest.raises(ConnectionError):
            cb.llamar(_falla)

    assert cb.abierto is False


def test_semiabierto_tras_el_enfriamiento_y_se_cierra_si_responde() -> None:
    reloj = Reloj()
    cb = CircuitBreaker(umbral=1, enfriamiento=30, reloj=reloj)
    with pytest.raises(ConnectionError):
        cb.llamar(_falla)
    reloj.t = 31

    assert cb.llamar(lambda: "ok") == "ok"
    assert cb.abierto is False


def test_semiabierto_vuelve_a_abrirse_si_falla() -> None:
    reloj = Reloj()
    cb = CircuitBreaker(umbral=1, enfriamiento=30, reloj=reloj)
    with pytest.raises(ConnectionError):
        cb.llamar(_falla)
    reloj.t = 31
    with pytest.raises(ConnectionError):
        cb.llamar(_falla)

    assert cb.abierto is True
