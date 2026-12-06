from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterator
from typing import Annotated

import pytest
from conformidad.http import Respuesta
from conformidad.verificaciones import (
    verificar_error,
    verificar_health,
    verificar_logs,
    verificar_metricas,
    verificar_ready,
    verificar_traceparent_generado,
    verificar_traceparent_reutilizado,
)
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel

from ated_chasis import Config, ErrorDeConfig, Usuario, emitir_jwt
from ated_chasis.adaptador_fastapi import (
    Chasis,
    instalar_chasis,
    requiere_rol,
    respuesta_problema,
)
from tests.conftest import SECRETO, TRACE, TRACEPARENT


class Aviso(BaseModel):
    texto: str


def crear_app(config: Config, **opciones: object) -> tuple[FastAPI, Chasis]:
    app = FastAPI()
    chasis = instalar_chasis(app, config, **opciones)  # type: ignore[arg-type]

    @app.get("/api/v1/eventos/{evento_id}")
    def obtener(evento_id: int) -> dict[str, int]:
        return {"id": evento_id}

    @app.post("/api/v1/avisos", status_code=202,
              dependencies=[Depends(requiere_rol("autoridad"))])
    def avisar(aviso: Aviso) -> dict[str, str]:
        return {"texto": aviso.texto}

    @app.get("/api/v1/falla")
    def falla() -> None:
        raise RuntimeError("dato sensible 12345678")

    @app.get("/publico/perfil")
    def perfil(usuario: Annotated[Usuario, Depends(requiere_rol())]) -> dict[str, str]:
        return {"id": usuario.id, "rol": usuario.rol}

    @app.get("/publico/conflicto")
    def conflicto(request: Request) -> JSONResponse:
        return respuesta_problema(request, 409, "Ya existe", cabeceras={"Retry-After": "5"},
                                  recurso="campana")

    return app, chasis


def token(rol: str = "operador", **opciones: object) -> dict[str, str]:
    return {"Authorization": f"Bearer {emitir_jwt('ana', rol, SECRETO, **opciones)}"}  # type: ignore[arg-type]


@pytest.fixture
def cliente(config: Config, capsys: pytest.CaptureFixture[str]) -> Iterator[TestClient]:
    app, _ = crear_app(config)
    with TestClient(app, raise_server_exceptions=False) as cliente:
        yield cliente


def mensajes(capsys: pytest.CaptureFixture[str]) -> list[str]:
    return [json.loads(linea)["message"] for linea in capsys.readouterr().out.splitlines()]


def a_respuesta(r: object) -> Respuesta:
    return Respuesta(r.status_code, {k.lower(): v for k, v in r.headers.items()}, r.text)  # type: ignore[attr-defined]


class TestConformidad:
    """Las mismas reglas que `python -m conformidad`, aplicadas sin red."""

    def test_health(self, cliente: TestClient) -> None:
        r = cliente.get("/health")

        assert verificar_health(a_respuesta(r)).ok
        assert r.json() == {"status": "UP", "service": "servicio-prueba", "version": "1.2.3",
                            "node": "sur"}

    def test_ready(self, cliente: TestClient) -> None:
        assert verificar_ready(a_respuesta(cliente.get("/ready"))).ok

    def test_metricas(self, cliente: TestClient) -> None:
        cliente.get("/health")

        assert verificar_metricas(a_respuesta(cliente.get("/metrics"))).ok

    def test_error_404_y_traceparent(self, cliente: TestClient) -> None:
        sin_traza = a_respuesta(cliente.get("/conformidad/ruta-inexistente"))
        con_traza = a_respuesta(cliente.get("/conformidad/ruta-inexistente",
                                            headers={"traceparent": TRACEPARENT}))

        assert verificar_error(sin_traza).ok
        assert verificar_traceparent_generado(sin_traza).ok
        assert verificar_traceparent_reutilizado(con_traza, TRACE).ok

    def test_logs_de_las_peticiones(self, cliente: TestClient,
                                    capsys: pytest.CaptureFixture[str]) -> None:
        cliente.get("/health", headers={"traceparent": TRACEPARENT})

        lineas = capsys.readouterr().out.splitlines()
        assert verificar_logs(lineas).ok
        acceso = json.loads(lineas[-1])
        assert acceso["message"].startswith("GET /health 200 ")
        assert acceso["trace_id"] == TRACE


class TestMetricasYLogs:
    def test_usa_la_plantilla_de_la_ruta(self, cliente: TestClient) -> None:
        for evento in (1, 2):
            cliente.get(f"/api/v1/eventos/{evento}", headers=token())
        cliente.get("/no-existe")

        texto = cliente.get("/metrics").text
        assert ('http_requests_total{service="servicio-prueba",'
                'route="/api/v1/eventos/{evento_id}",status="200"} 2') in texto
        assert 'route="desconocida",status="404"' in texto
        assert "/api/v1/eventos/1" not in texto

    def test_405_conserva_la_plantilla(self, cliente: TestClient) -> None:
        r = cliente.delete("/health")

        assert r.status_code == 405
        assert r.headers["content-type"] == "application/problem+json"
        assert 'route="/health",status="405"' in cliente.get("/metrics").text

    def test_niveles_del_log_de_acceso(self, cliente: TestClient,
                                       capsys: pytest.CaptureFixture[str]) -> None:
        capsys.readouterr()
        cliente.get("/health")
        cliente.get("/no-existe")
        cliente.get("/api/v1/falla", headers=token())

        niveles = [json.loads(x)["level"] for x in capsys.readouterr().out.splitlines()
                   if " ms" in json.loads(x)["message"]]
        assert niveles == ["INFO", "WARN", "ERROR"]

    def test_metrics_no_aparece_en_openapi(self, cliente: TestClient) -> None:
        rutas = cliente.get("/openapi.json").json()["paths"]

        assert "/health" in rutas and "/ready" in rutas and "/metrics" not in rutas


class TestErrores:
    def test_validacion_422(self, cliente: TestClient) -> None:
        r = cliente.post("/api/v1/avisos", json={}, headers=token("autoridad"))

        assert r.status_code == 422
        assert r.json()["title"] == "Solicitud inválida"
        assert r.json()["errors"][0]["campo"] == "body.texto"
        assert r.json()["trace_id"]

    def test_excepcion_no_controlada_500_sin_filtrar_datos(
        self, cliente: TestClient, capsys: pytest.CaptureFixture[str]
    ) -> None:
        capsys.readouterr()
        r = cliente.get("/api/v1/falla", headers={**token(), "traceparent": TRACEPARENT})

        assert r.status_code == 500
        assert r.headers["content-type"] == "application/problem+json"
        assert r.json()["trace_id"] == TRACE
        assert r.headers["traceparent"].split("-")[1] == TRACE
        registrados = mensajes(capsys)
        assert "excepción no controlada en /api/v1/falla (RuntimeError)" in registrados
        assert not any("12345678" in m for m in registrados)
        assert "12345678" not in r.text

    def test_respuesta_problema_para_los_servicios(self, cliente: TestClient) -> None:
        r = cliente.get("/publico/conflicto", headers={"traceparent": TRACEPARENT})

        assert r.status_code == 409
        assert r.headers["retry-after"] == "5"
        assert r.json() == {"type": "about:blank", "title": "Conflict", "status": 409,
                            "detail": "Ya existe", "instance": "/publico/conflicto",
                            "trace_id": TRACE, "recurso": "campana"}


class TestJwt:
    def test_con_token_valido(self, cliente: TestClient) -> None:
        assert cliente.get("/api/v1/eventos/7", headers=token()).json() == {"id": 7}

    @pytest.mark.parametrize(
        ("cabeceras", "detalle"),
        [
            ({}, "Falta la cabecera Authorization"),
            ({"Authorization": "Basic abc"}, "Falta la cabecera Authorization"),
            ({"Authorization": "Bearer x.y.z"}, "decodificar"),
            ({"Authorization": f"Bearer {emitir_jwt('ana', 'operador', 'otro')}"}, "Firma"),
        ],
    )
    def test_sin_token_valido_401(self, cliente: TestClient, cabeceras: dict[str, str],
                                  detalle: str) -> None:
        r = cliente.get("/api/v1/eventos/7", headers={**cabeceras, "traceparent": TRACEPARENT})

        assert r.status_code == 401
        assert r.headers["www-authenticate"] == "Bearer"
        assert r.headers["content-type"] == "application/problem+json"
        assert detalle in r.json()["detail"]
        assert r.json()["trace_id"] == TRACE

    def test_token_expirado(self, cliente: TestClient) -> None:
        vencido = token(ahora=time.time() - 7200, ttl=60)

        assert cliente.get("/api/v1/eventos/7", headers=vencido).json()["detail"] == (
            "El token expiró")

    def test_401_cuenta_en_las_metricas_con_su_ruta(self, cliente: TestClient) -> None:
        cliente.get("/api/v1/eventos/7")

        assert 'route="/api/v1/eventos/{evento_id}",status="401"' in cliente.get("/metrics").text

    def test_rol_no_permitido_403(self, cliente: TestClient) -> None:
        r = cliente.post("/api/v1/avisos", json={"texto": "helada"}, headers=token("operador"))

        assert r.status_code == 403
        assert "requiere: autoridad" in r.json()["detail"]

    def test_rol_permitido(self, cliente: TestClient) -> None:
        r = cliente.post("/api/v1/avisos", json={"texto": "helada"}, headers=token("autoridad"))

        assert r.status_code == 202

    def test_requiere_rol_fuera_de_las_rutas_protegidas(self, cliente: TestClient) -> None:
        assert cliente.get("/publico/perfil").status_code == 401
        assert cliente.get("/publico/perfil", headers=token("funcionario")).json() == {
            "id": "ana", "rol": "funcionario"}

    def test_salud_y_metricas_son_publicas(self, cliente: TestClient) -> None:
        for ruta in ("/health", "/ready", "/metrics"):
            assert cliente.get(ruta).status_code == 200

    def test_sin_secreto_no_arranca(self, config: Config) -> None:
        sin_secreto = Config(config.identidad, config.puerto, None, config.jwt_emisor)

        with pytest.raises(ErrorDeConfig, match="ATED_JWT_SECRET"):
            instalar_chasis(FastAPI(), sin_secreto)

    def test_servicio_interno_sin_jwt(self, config: Config) -> None:
        sin_secreto = Config(config.identidad, config.puerto, None, config.jwt_emisor)
        app, _ = crear_app(sin_secreto, prefijos_protegidos=())

        with TestClient(app) as cliente:
            assert cliente.get("/api/v1/eventos/7").status_code == 200
            assert cliente.get("/publico/perfil", headers=token()).status_code == 401

    def test_rol_desconocido_es_error_de_programacion(self) -> None:
        with pytest.raises(ValueError, match="administrador"):
            requiere_rol("administrador")


class TestReady:
    def crear(self, config: Config, comprobaciones: dict[str, Callable[[], bool]]) -> FastAPI:
        app, _ = crear_app(config, comprobaciones=comprobaciones)
        return app

    def test_503_si_una_dependencia_cae(self, config: Config,
                                        capsys: pytest.CaptureFixture[str]) -> None:
        app = self.crear(config, {"bd": lambda: True, "broker": lambda: False})

        with TestClient(app) as cliente:
            r = cliente.get("/ready")

        assert r.status_code == 503
        assert r.json()["status"] == "DOWN"
        assert verificar_ready(a_respuesta(r)).ok
        assert "no está listo: broker" in mensajes(capsys)

    def test_ciclo_de_vida(self, config: Config, capsys: pytest.CaptureFixture[str]) -> None:
        app, chasis = crear_app(config)

        with TestClient(app) as cliente:
            assert cliente.get("/ready").status_code == 200
        # Tras el apagado ya no está listo.
        assert not chasis.disponibilidad.esta_lista()
        mensajes = [json.loads(x)["message"] for x in capsys.readouterr().out.splitlines()]
        assert mensajes[0] == "servicio listo en el nodo sur"
        assert mensajes[-1] == "servicio detenido"

    def test_apagado_en_curso_503(self, config: Config) -> None:
        app, chasis = crear_app(config)

        with TestClient(app) as cliente:
            chasis.disponibilidad.marcar_no_lista()  # lo que hace el ciclo de vida con SIGTERM
            r = cliente.get("/ready")

        assert r.status_code == 503 and r.json()["status"] == "DOWN"


def test_sin_configurar_log(config: Config, capsys: pytest.CaptureFixture[str]) -> None:
    app, _ = crear_app(config, configurar_log=False)

    with TestClient(app) as cliente:
        cliente.get("/health")

    assert capsys.readouterr().out == ""
