from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import httpx

from domain.campana import CriteriosSegmentacion
from domain.errores import PadronNoDisponible
from infrastructure.circuit_breaker import CircuitBreaker, CircuitoAbierto

# Estándar del chasis (chassis/cross-cutting/circuit-breaker/ESTANDAR.md).
TIMEOUT_SEGUNDOS = 2.0
REINTENTOS = 3
BACKOFF_BASE = 0.2
_REINTENTABLES = {502, 503, 504}


@dataclass(frozen=True)
class ProductorPadron:
    id: str
    cultivo: str
    region: str
    correo: str


class _FalloTransitorio(Exception):
    def __init__(self, motivo: str, espera: float | None = None) -> None:
        super().__init__(motivo)
        self.espera = espera


class ClientePadronHttp:
    """Cliente de `GET /productores` del padrón con timeout, reintentos y circuit breaker.

    Supuesto de contrato (PAD-11 aún no lo publica): la respuesta es
    `{"items": [{"id", "cultivo", "region", "correo"}], "total": n}`.
    """

    def __init__(  # pylint: disable=too-many-arguments  # parámetros solo por nombre
        self,
        base_url: str,
        *,
        transport: httpx.BaseTransport | None = None,
        reintentos: int = REINTENTOS,
        timeout: float = TIMEOUT_SEGUNDOS,
        breaker: CircuitBreaker | None = None,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout, transport=transport)
        self._reintentos = reintentos
        self._breaker = breaker or CircuitBreaker(excepciones=(_FalloTransitorio,))
        self._dormir = dormir

    def listar_productores(
        self,
        *,
        cultivo: str,
        regiones: tuple[str, ...] | None,
        pagina: int,
        tamano: int,
    ) -> list[ProductorPadron]:
        params: dict[str, Any] = {"cultivo": cultivo, "pagina": pagina, "tamano": tamano}
        if regiones:
            params["region"] = ",".join(regiones)
        cuerpo = self._get(params)
        return [
            ProductorPadron(
                id=str(i["id"]), cultivo=i["cultivo"], region=i["region"], correo=i["correo"]
            )
            for i in cuerpo.get("items", [])
        ]

    def contar_productores(self, criterios: CriteriosSegmentacion) -> int:
        cuerpo = self._get(
            {
                "cultivo": criterios.cultivo,
                "region": ",".join(criterios.regiones),
                "pagina": 1,
                "tamano": 1,
            }
        )
        return int(cuerpo.get("total", len(cuerpo.get("items", []))))

    def _get(self, params: dict[str, Any]) -> dict[str, Any]:
        try:
            return self._breaker.llamar(lambda: self._con_reintentos(params))
        except CircuitoAbierto as exc:
            raise PadronNoDisponible("el padrón no responde (circuito abierto)") from exc
        except _FalloTransitorio as exc:
            raise PadronNoDisponible(f"el padrón no responde: {exc}") from exc

    def _con_reintentos(self, params: dict[str, Any]) -> dict[str, Any]:
        ultimo: _FalloTransitorio | None = None
        for intento in range(self._reintentos + 1):
            if intento > 0 and ultimo is not None:
                espera = ultimo.espera
                self._dormir(espera if espera is not None else BACKOFF_BASE * 2 ** (intento - 1))
            try:
                respuesta = self._http.get("/productores", params=params)
            except httpx.TransportError as exc:  # conexión, timeout, etc.
                ultimo = _FalloTransitorio(type(exc).__name__)
                continue
            if respuesta.status_code in _REINTENTABLES:
                espera = respuesta.headers.get("Retry-After")
                ultimo = _FalloTransitorio(
                    f"HTTP {respuesta.status_code}", float(espera) if espera else None
                )
                continue
            if respuesta.status_code >= 400:
                # 4xx y 500 no se reintentan ni cuentan para el circuito.
                raise PadronNoDisponible(f"el padrón respondió HTTP {respuesta.status_code}")
            body: dict[str, Any] = respuesta.json()
            return body
        assert ultimo is not None
        raise ultimo
