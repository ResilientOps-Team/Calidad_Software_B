"""Carga sobre `/api/v1/eventos` e `/api/v1/indicadores` de eventos-trazabilidad (EVT-17).

Mezcla realista: la mayoría registra una atención, otros consultan un evento ya registrado y
algunos piden los indicadores del tablero. Al terminar compara con el SLO del módulo 7 y sale con
código 1 si no se cumple: **p95 ≤ 300 ms** y **errores < 1 %** en cada endpoint.

    locust -f carga/locustfile.py --host http://localhost:8083 --headless \
        -u 50 -r 10 -t 1m --csv carga/reportes/eventos

Más en `carga/README.md`.
"""

from __future__ import annotations

import os
import random
from datetime import UTC, datetime, timedelta

from locust import HttpUser, between, events, task

P95_MAX_MS = float(os.getenv("ATED_SLO_P95_MS", "300"))
ERRORES_MAX = float(os.getenv("ATED_SLO_ERRORES", "0.01"))

TIPOS = ("administracion_medicamento",)
MEDICAMENTOS = ("aspirina 100 mg", "paracetamol 500 mg", "ibuprofeno 400 mg", "amoxicilina 500 mg")
ESPECIALIDADES = ("medicina general", "pediatria", "cardiologia", "medicina interna")
NIVELES = ("region", "provincia", "distrito")


def _evento() -> dict[str, object]:
    # Coordenadas dentro del Perú (aprox.): lat -18.3 a -0.04, lon -81.3 a -68.7.
    momento = datetime.now(UTC) - timedelta(minutes=random.randint(0, 60 * 24 * 30))
    return {
        "tipo": random.choice(TIPOS),
        "medicamento": random.choice(MEDICAMENTOS),
        "profesional_id": f"CMP-{random.randint(10000, 99999)}",
        "especialidad": random.choice(ESPECIALIDADES),
        "lat": round(random.uniform(-18.3, -0.04), 4),
        "lon": round(random.uniform(-81.3, -68.7), 4),
        "timestamp": momento.isoformat(),
    }


class UsuarioEventos(HttpUser):
    wait_time = between(0.1, 0.5)

    def on_start(self) -> None:
        self.ids: list[str] = []

    @task(6)
    def registrar_evento(self) -> None:
        with self.client.post(
            "/api/v1/eventos", json=_evento(), name="POST /api/v1/eventos", catch_response=True
        ) as r:
            if r.status_code == 201:
                self.ids.append(r.json()["id"])
                del self.ids[:-50]  # solo se recuerdan los últimos
                r.success()
            else:
                r.failure(f"HTTP {r.status_code}")

    @task(3)
    def consultar_evento(self) -> None:
        if not self.ids:
            return
        self.client.get(
            f"/api/v1/eventos/{random.choice(self.ids)}", name="GET /api/v1/eventos/{id}"
        )

    @task(1)
    def indicadores(self) -> None:
        self.client.get(
            f"/api/v1/indicadores?nivel={random.choice(NIVELES)}",
            name="GET /api/v1/indicadores",
        )


@events.quitting.add_listener
def verificar_slo(environment, **_kwargs) -> None:  # type: ignore[no-untyped-def]
    """Falla la ejecución si algún endpoint incumple el SLO (sirve como compuerta de CI)."""
    incumplimientos = []
    for nombre, s in environment.stats.entries.items():
        endpoint = nombre[0]
        if s.num_requests == 0:
            continue
        p95 = s.get_response_time_percentile(0.95)
        errores = s.num_failures / s.num_requests
        print(f"{endpoint:32} p95={p95:7.1f} ms  errores={errores:6.2%}  n={s.num_requests}")
        if p95 > P95_MAX_MS:
            incumplimientos.append(f"{endpoint}: p95 {p95:.0f} ms > {P95_MAX_MS:.0f} ms")
        if errores > ERRORES_MAX:
            incumplimientos.append(f"{endpoint}: errores {errores:.2%} > {ERRORES_MAX:.0%}")
    if incumplimientos:
        print("SLO NO CUMPLIDO:\n  " + "\n  ".join(incumplimientos))
        environment.process_exit_code = 1
