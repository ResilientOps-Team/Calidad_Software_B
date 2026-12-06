from __future__ import annotations

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"
TRACEPARENT = f"00-{TRACE}-00f067aa0ba902b7-01"


class TestSalud:
    def test_health_cumple_estandar_del_chasis(self, cliente: TestClient) -> None:
        r = cliente.get("/health")

        assert r.status_code == 200
        assert r.json() == {
            "status": "UP",
            "service": "notificaciones",
            "version": "0.1.0",
            "node": "sur",
        }

    def test_ready_responde(self, cliente: TestClient) -> None:
        assert cliente.get("/ready").status_code == 200


class TestTraceparent:
    def test_genera_una_traza_si_no_llega(self, cliente: TestClient) -> None:
        cabecera = cliente.get("/health").headers["traceparent"]

        version, trace_id, span_id, flags = cabecera.split("-")
        assert (version, flags) == ("00", "01")
        assert len(trace_id) == 32 and trace_id != "0" * 32
        assert len(span_id) == 16

    def test_reutiliza_la_traza_que_llega(self, cliente: TestClient) -> None:
        r = cliente.get("/health", headers={"traceparent": TRACEPARENT})

        assert r.headers["traceparent"].split("-")[1] == TRACE
        assert r.headers["traceparent"] != TRACEPARENT  # span nuevo

    @pytest.mark.parametrize("invalido", ["basura", f"00-{'0' * 32}-00f067aa0ba902b7-01"])
    def test_ignora_un_traceparent_invalido(self, cliente: TestClient, invalido: str) -> None:
        r = cliente.get("/health", headers={"traceparent": invalido})

        assert r.headers["traceparent"].split("-")[1] not in invalido


class TestErrores:
    def test_ruta_inexistente_con_problem_details_y_trace_id(self, cliente: TestClient) -> None:
        r = cliente.get("/no-existe", headers={"traceparent": TRACEPARENT})

        assert r.status_code == 404
        assert r.headers["content-type"].startswith("application/problem+json")
        assert r.json()["trace_id"] == TRACE
        assert r.json()["status"] == 404

    def test_metodo_no_permitido(self, cliente: TestClient) -> None:
        r = cliente.delete("/api/v1/campanas")

        assert r.status_code == 405
        assert r.headers["content-type"].startswith("application/problem+json")


class TestCampanasPendientes:
    """El esqueleto valida la entrada del contrato y responde 501 hasta NOT-03 y NOT-05."""

    def test_crear_campana_valida_responde_501(
        self, cliente: TestClient, cuerpo_campana: dict[str, Any]
    ) -> None:
        r = cliente.post("/api/v1/campanas", json=cuerpo_campana)

        assert r.status_code == 501
        assert r.headers["content-type"].startswith("application/problem+json")
        assert "NOT-03" in r.json()["detail"]

    def test_obtener_campana_responde_501(self, cliente: TestClient) -> None:
        r = cliente.get(f"/api/v1/campanas/{uuid4()}")

        assert r.status_code == 501
        assert "NOT-05" in r.json()["detail"]

    def test_obtener_campana_con_id_invalido_es_422(self, cliente: TestClient) -> None:
        assert cliente.get("/api/v1/campanas/no-es-uuid").status_code == 422


class TestValidacionDeCampana:
    def errores(self, cliente: TestClient, cuerpo: dict[str, Any]) -> list[dict[str, str]]:
        r = cliente.post("/api/v1/campanas", json=cuerpo)
        assert r.status_code == 422, r.text
        assert r.json()["title"] == "Solicitud inválida"
        errores: list[dict[str, str]] = r.json()["errors"]
        return errores

    def test_un_solo_criterio_basta(
        self, cliente: TestClient, cuerpo_campana: dict[str, Any]
    ) -> None:
        cuerpo_campana["criterios"] = {"cultivo": "fresa"}

        assert cliente.post("/api/v1/campanas", json=cuerpo_campana).status_code == 501

    def test_sin_criterios_es_invalido(
        self, cliente: TestClient, cuerpo_campana: dict[str, Any]
    ) -> None:
        cuerpo_campana["criterios"] = {}

        errores = self.errores(cliente, cuerpo_campana)

        assert errores[0]["campo"] == "body.criterios"
        assert "al menos un criterio" in errores[0]["mensaje"]

    def test_criterio_null_es_invalido(
        self, cliente: TestClient, cuerpo_campana: dict[str, Any]
    ) -> None:
        cuerpo_campana["criterios"] = {"cultivo": "fresa", "region": None}

        assert "null" in self.errores(cliente, cuerpo_campana)[0]["mensaje"]

    def test_marcador_desconocido_es_invalido(
        self, cliente: TestClient, cuerpo_campana: dict[str, Any]
    ) -> None:
        cuerpo_campana["mensaje"]["cuerpo"] = "Hola {nombres} {apellido}"

        assert self.errores(cliente, cuerpo_campana) == [
            {"campo": "body.mensaje.cuerpo", "mensaje": "Marcador desconocido: {apellido}"}
        ]

    @pytest.mark.parametrize(
        ("ruta", "valor"),
        [
            (("nombre",), ""),
            (("mensaje", "asunto"), "x" * 151),
            (("mensaje", "cuerpo"), ""),
            (("criterios", "cultivo"), ""),
            (("criterios", "region"), "x" * 51),
        ],
    )
    def test_limites_de_longitud(
        self,
        cliente: TestClient,
        cuerpo_campana: dict[str, Any],
        ruta: tuple[str, ...],
        valor: str,
    ) -> None:
        destino = cuerpo_campana
        for clave in ruta[:-1]:
            destino = destino[clave]
        destino[ruta[-1]] = valor

        assert self.errores(cliente, cuerpo_campana)[0]["campo"] == ".".join(("body", *ruta))

    @pytest.mark.parametrize("seccion", [None, "criterios", "mensaje"])
    def test_campos_desconocidos_se_rechazan(
        self, cliente: TestClient, cuerpo_campana: dict[str, Any], seccion: str | None
    ) -> None:
        (cuerpo_campana[seccion] if seccion else cuerpo_campana)["extra"] = 1

        assert self.errores(cliente, cuerpo_campana)

    @pytest.mark.parametrize("faltante", ["nombre", "criterios", "mensaje"])
    def test_campos_obligatorios(
        self, cliente: TestClient, cuerpo_campana: dict[str, Any], faltante: str
    ) -> None:
        del cuerpo_campana[faltante]

        assert self.errores(cliente, cuerpo_campana)[0]["campo"] == f"body.{faltante}"
