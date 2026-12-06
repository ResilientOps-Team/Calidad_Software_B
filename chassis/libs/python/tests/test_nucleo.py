"""Núcleo sin HTTP: configuración, traza, errores, logs, métricas, salud."""

from __future__ import annotations

import asyncio
import io
import json
import logging
import re

import pytest
from conformidad.http import Respuesta
from conformidad.verificaciones import verificar_logs, verificar_metricas

from ated_chasis import (
    ErrorDeConfig,
    IdentidadServicio,
    Metricas,
    cabeceras_salientes,
    configurar_logs,
    leer_config,
    problema,
    traza_actual,
    traza_de_peticion,
)
from ated_chasis import salud as modulo_salud
from ated_chasis.salud import Disponibilidad, cuerpo_salud, dependencias_caidas
from ated_chasis.traza import leer_traceparent, nuevo_id, restablecer_traza, usar_traza
from tests.conftest import TRACE, TRACEPARENT


class TestConfig:
    def test_valores_por_defecto(self) -> None:
        config = leer_config("padron-ciudadano", "0.2.0", 8081, entorno={})

        assert config.identidad == IdentidadServicio("padron-ciudadano", "0.2.0", "local")
        assert config.puerto == 8081
        assert config.jwt_secreto is None
        assert config.jwt_emisor == "ated-dev"

    def test_lee_las_variables_ated(self) -> None:
        config = leer_config("x", "0.1.0", 1, entorno={
            "ATED_SERVICE_NAME": "eventos-trazabilidad", "ATED_SERVICE_VERSION": "1.0.0",
            "ATED_NODO": " norte ", "ATED_PORT": "8083", "ATED_JWT_SECRET": " s3 ",
            "ATED_JWT_ISSUER": "otro",
        })

        assert config.identidad == IdentidadServicio("eventos-trazabilidad", "1.0.0", "norte")
        assert config.puerto == 8083
        assert config.jwt_secreto == " s3 "  # el secreto no se recorta
        assert config.jwt_emisor == "otro"

    def test_variables_vacias_usan_el_valor_por_defecto(self) -> None:
        config = leer_config("x", "0.1.0", 1, entorno={"ATED_NODO": "  ", "ATED_JWT_SECRET": ""})

        assert config.identidad.nodo == "local"
        assert config.jwt_secreto is None

    @pytest.mark.parametrize("puerto", ["0", "65536", "-1", "+80", "80a", "8 0"])
    def test_puerto_invalido_no_arranca(self, puerto: str) -> None:
        with pytest.raises(ErrorDeConfig, match="ATED_PORT"):
            leer_config("x", "0.1.0", 1, entorno={"ATED_PORT": puerto})


class TestTraza:
    def test_continua_una_traza_valida(self) -> None:
        traza = traza_de_peticion(TRACEPARENT)

        assert traza.trace_id == TRACE
        assert traza.span_id != "00f067aa0ba902b7"
        assert re.fullmatch(r"00-[0-9a-f]{32}-[0-9a-f]{16}-01", traza.traceparent())

    def test_respeta_el_flag_de_muestreo(self) -> None:
        assert traza_de_peticion(f"00-{TRACE}-00f067aa0ba902b7-00").traceparent().endswith("-00")

    def test_version_superior_con_campos_extra(self) -> None:
        assert leer_traceparent(f"01-{TRACE}-00f067aa0ba902b7-01-extra") == (TRACE, True)

    @pytest.mark.parametrize(
        "cabecera",
        [
            None,
            "",
            "basura",
            TRACEPARENT.upper(),  # W3C exige minúsculas
            f"00-{'0' * 32}-00f067aa0ba902b7-01",
            f"00-{TRACE}-{'0' * 16}-01",
            f"ff-{TRACE}-00f067aa0ba902b7-01",
            f"00-{TRACE}-00f067aa0ba902b7-01-extra",  # la versión 00 mide 55
            f"01-{TRACE}-00f067aa0ba902b7-01x",
            f"00_{TRACE}-00f067aa0ba902b7-01",
            f"00-{TRACE[:-1]}g-00f067aa0ba902b7-01",
        ],
    )
    def test_cabecera_invalida_inicia_una_traza_nueva(self, cabecera: str | None) -> None:
        assert leer_traceparent(cabecera) is None
        traza = traza_de_peticion(cabecera)
        assert re.fullmatch(r"[0-9a-f]{32}", traza.trace_id) and traza.trace_id != "0" * 32

    def test_admite_espacios_alrededor(self) -> None:
        assert leer_traceparent(f"  {TRACEPARENT}\t") == (TRACE, True)

    def test_nuevo_id_nunca_es_cero(self, monkeypatch: pytest.MonkeyPatch) -> None:
        valores = iter(["0000", "00ab"])
        monkeypatch.setattr("ated_chasis.traza.secrets.token_hex", lambda _: next(valores))

        assert nuevo_id(2) == "00ab"

    def test_cabeceras_salientes_usan_la_traza_actual(self) -> None:
        traza = traza_de_peticion(TRACEPARENT)
        token = usar_traza(traza)
        try:
            assert traza_actual() is traza
            assert cabeceras_salientes() == {"traceparent": traza.traceparent()}
        finally:
            restablecer_traza(token)

        assert traza_actual() is None
        nueva = cabeceras_salientes()["traceparent"]
        assert leer_traceparent(nueva) is not None and TRACE not in nueva


class TestProblema:
    def test_campos_del_estandar(self) -> None:
        assert problema(404, "La ruta no existe.", TRACE, instancia="/x") == {
            "type": "about:blank",
            "title": "Not Found",
            "status": 404,
            "detail": "La ruta no existe.",
            "instance": "/x",
            "trace_id": TRACE,
        }

    def test_errores_y_extensiones(self) -> None:
        cuerpo = problema(422, "d", None, titulo="Solicitud inválida",
                          errores=[{"campo": "body.x", "mensaje": "m"}], reintentar_en=5)

        assert cuerpo["title"] == "Solicitud inválida"
        assert cuerpo["errors"] == [{"campo": "body.x", "mensaje": "m"}]
        assert cuerpo["reintentar_en"] == 5
        assert "instance" not in cuerpo

    def test_codigo_desconocido(self) -> None:
        assert problema(599, "d", TRACE)["title"] == "Error"

    @pytest.mark.parametrize("status", [200, 302, 600])
    def test_solo_codigos_de_error(self, status: int) -> None:
        with pytest.raises(ValueError):
            problema(status, "d", TRACE)


class TestLogs:
    def escribir(
        self, identidad: IdentidadServicio, *registros: tuple[int, str, dict[str, str]]
    ) -> list[str]:
        flujo = io.StringIO()
        log = configurar_logs(identidad, flujo)
        for nivel, mensaje, extra in registros:
            log.log(nivel, mensaje, extra=extra)
        return flujo.getvalue().splitlines()

    def test_siete_campos_y_pasa_la_conformidad(self, identidad: IdentidadServicio) -> None:
        lineas = self.escribir(identidad, (logging.INFO, "ciudadano consultado",
                                           {"trace_id": TRACE}))

        linea = json.loads(lineas[0])
        assert {k: linea[k] for k in ("level", "service", "version", "node", "trace_id",
                                      "message")} == {
            "level": "INFO", "service": "servicio-prueba", "version": "1.2.3", "node": "sur",
            "trace_id": TRACE, "message": "ciudadano consultado",
        }
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", linea["timestamp"])
        assert verificar_logs(lineas).ok

    @pytest.mark.parametrize(("nivel", "esperado"),
                             [(logging.DEBUG, "DEBUG"), (logging.WARNING, "WARN"),
                              (logging.ERROR, "ERROR"), (logging.CRITICAL, "ERROR")])
    def test_niveles_del_estandar(self, identidad: IdentidadServicio, nivel: int,
                                  esperado: str) -> None:
        flujo = io.StringIO()
        configurar_logs(identidad, flujo, nivel=logging.DEBUG).log(nivel, "m")

        assert json.loads(flujo.getvalue())["level"] == esperado

    def test_toma_la_traza_de_la_peticion_en_curso(self, identidad: IdentidadServicio) -> None:
        token = usar_traza(traza_de_peticion(TRACEPARENT))
        try:
            lineas = self.escribir(identidad, (logging.INFO, "m", {}))
        finally:
            restablecer_traza(token)

        assert json.loads(lineas[0])["trace_id"] == TRACE

    def test_mensaje_multilinea_queda_en_una_linea(self, identidad: IdentidadServicio) -> None:
        lineas = self.escribir(identidad, (logging.INFO, "uno\ndos ñandú", {}))

        assert len(lineas) == 1
        assert json.loads(lineas[0])["message"] == "uno\ndos ñandú"

    def test_excepcion_solo_con_su_tipo(self, identidad: IdentidadServicio) -> None:
        flujo = io.StringIO()
        log = configurar_logs(identidad, flujo)
        try:
            raise ValueError("dato personal 12345678")
        except ValueError:
            log.exception("falló el lote")

        assert json.loads(flujo.getvalue())["message"] == "falló el lote (ValueError)"

    def test_reemplaza_los_logs_de_uvicorn(self, identidad: IdentidadServicio) -> None:
        flujo = io.StringIO()
        configurar_logs(identidad, flujo)
        logging.getLogger("uvicorn.error").info("Started server process")
        logging.getLogger("uvicorn.access").info('127.0.0.1 - "GET / HTTP/1.1" 200')

        lineas = flujo.getvalue().splitlines()
        assert [json.loads(x)["message"] for x in lineas] == ["Started server process"]


class TestMetricas:
    def test_formato_que_acepta_la_conformidad(self) -> None:
        metricas = Metricas("motor")
        metricas.registrar("/api/v1/agrupar", 200, 0.42)
        metricas.registrar("/api/v1/agrupar", 200, 0.1)
        metricas.registrar("/health", 200, 0.001)

        texto = metricas.exponer()

        assert verificar_metricas(Respuesta(200, {}, texto)).ok
        assert ('http_requests_total{service="motor",route="/api/v1/agrupar",status="200"} 2'
                in texto)
        assert ('http_request_duration_seconds_bucket{service="motor",route="/api/v1/agrupar",'
                'status="200",le="0.3"} 1') in texto
        assert ('http_request_duration_seconds_bucket{service="motor",route="/api/v1/agrupar",'
                'status="200",le="0.5"} 2') in texto
        assert 'le="2.0"' in texto and 'le="+Inf"' in texto
        assert ('http_request_duration_seconds_sum{service="motor",route="/api/v1/agrupar",'
                'status="200"} 0.52') in texto

    def test_buckets_acumulados_y_limites(self) -> None:
        metricas = Metricas("s", limites=(0.1, 1.0))
        for segundos in (0.1, 0.5, 3.0, -1.0):
            metricas.registrar("/r", 200, segundos)

        texto = metricas.exponer()

        assert 'le="0.1"} 2' in texto  # 0.1 y el negativo (que cuenta como 0)
        assert 'le="1.0"} 3' in texto
        assert 'le="+Inf"} 4' in texto

    def test_escapa_las_etiquetas(self) -> None:
        metricas = Metricas('s"\\')
        metricas.registrar("/a\nb", 500, 0.0)

        assert 'service="s\\"\\\\",route="/a\\nb",status="500"' in metricas.exponer()

    def test_sin_peticiones_solo_declara_las_metricas(self) -> None:
        texto = Metricas("s").exponer()

        assert "# TYPE http_requests_total counter" in texto
        assert "# TYPE http_request_duration_seconds histogram" in texto

    @pytest.mark.parametrize("limites", [(), (1.0, 0.5), (0.5, 0.5)])
    def test_limites_invalidos(self, limites: tuple[float, ...]) -> None:
        with pytest.raises(ValueError):
            Metricas("s", limites=limites)


class TestSalud:
    def test_cuerpo(self, identidad: IdentidadServicio) -> None:
        assert cuerpo_salud(identidad) == {"status": "UP", "service": "servicio-prueba",
                                           "version": "1.2.3", "node": "sur"}
        assert cuerpo_salud(identidad, arriba=False)["status"] == "DOWN"

    def test_disponibilidad(self) -> None:
        disponibilidad = Disponibilidad()
        assert disponibilidad.esta_lista()
        disponibilidad.marcar_no_lista()
        assert not disponibilidad.esta_lista()
        disponibilidad.marcar_lista()
        assert disponibilidad.esta_lista()

    def test_dependencias_caidas(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(modulo_salud, "TIMEOUT_COMPROBACION", 0.05)

        async def bd_ok() -> bool:
            return True

        async def lenta() -> bool:
            await asyncio.sleep(1)
            return True

        def falla() -> bool:
            raise ConnectionError("sin red")

        caidas = asyncio.run(dependencias_caidas({
            "bd": bd_ok, "broker": lambda: True, "padron": lambda: False, "lenta": lenta,
            "smtp": falla,
        }))

        assert caidas == ["padron", "lenta", "smtp"]
