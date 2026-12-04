# G4 · Eventos con trazabilidad y Notificaciones masivas (Python)

**Misión:** dos ideas del video.

1. **"Detrás de una aspirina hay veinte datos"** → `eventos-trazabilidad` recibe un evento mínimo
   y deriva automáticamente la información útil para decidir.
2. **"Avisar a 300 000 productores de fresa en segundos"** → `notificaciones` segmenta, encola y
   envía con workers que escalan horizontalmente.

Además, G4 genera los **datos sintéticos** que usa todo el proyecto.

**Dueño de:** `services/eventos-trazabilidad`, `services/notificaciones`, `chassis/libs/python`, `data/`.
**Stack:** Python 3.12, FastAPI, pydantic, SQLAlchemy + Alembic, pytest, pytest-cov,
`unittest.mock`/respx, Testcontainers, Behave, pact-python, pylint, mypy, ruff, mutmut,
pip-audit, Locust, aio-pika (RabbitMQ).

## Datos derivados de un evento (ejemplo "aspirina")

Entrada: `tipo`, `medicamento`, `profesional_id`, `especialidad`, `lat`, `lon`, `timestamp`.
Derivados: código de ubigeo, distrito, provincia, región, macro-región (norte/centro/sur), día de
la semana, turno (mañana/tarde/noche), feriado sí/no, semana epidemiológica, edad del paciente
(desde el padrón), nodo que atendió, `trace_id`, etc.

## Tareas · eventos-trazabilidad

| ID | Mód. | Tarea | Criterio de aceptación | Depende de |
|----|:----:|-------|------------------------|------------|
| EVT-01 | 1 | Requisitos de calidad de eventos y notificaciones | Umbrales: cobertura ≥ 70 %, p95 ≤ 300 ms, 99 % de mensajes en < 60 s | — |
| EVT-02 | 2 | Esqueleto FastAPI con `src/{api,application,domain}` y `pyproject.toml` | `pytest` pasa en local | PLT-07 |
| EVT-03 | 2 | `openapi.yaml` v1 de eventos | Aprobado por G5 | — |
| EVT-04 | 3 | Kata TDD: derivar distrito/provincia/región desde un código de ubigeo | Historial rojo → verde → refactor | — |
| EVT-05 | 3 | `chassis/libs/python`: middleware de health, métricas, logs JSON, `traceparent`, errores RFC 9457, JWT | Pasa la prueba de conformidad PLT-11 | PLT-08 |
| EVT-06 | 3 | Dominio con TDD: enriquecimiento de eventos (coordenadas → ubigeo, turno, día, semana epidemiológica) | Pruebas parametrizadas; cobertura ≥ 70 % | EVT-04 |
| EVT-07 ⭐ | 4 | `POST /eventos`, `GET /eventos/{id}` con todos los datos derivados | Un evento de 7 campos devuelve ≥ 20 | EVT-06 |
| EVT-08 | 4 | `GET /indicadores?nivel=&desde=` (nivel: región, provincia o distrito) | Consumido por el tablero | EVT-07 |
| EVT-09 | 4 | Persistencia en CockroachDB con Alembic y pruebas de integración (Testcontainers) | Tests de integración en CI | PLT-14 |
| EVT-10 | 4 | Publicar `evento.registrado` en RabbitMQ con `traceparent` en las cabeceras | Mensaje visible en la cola con el mismo `trace_id` | PLT-13 |
| EVT-11 | 4 | BDD con Behave: "registrar una atención en Puno y verla en los indicadores de la región" | `.feature` en verde | EVT-08 |

## Tareas · notificaciones

| ID | Mód. | Tarea | Criterio de aceptación | Depende de |
|----|:----:|-------|------------------------|------------|
| NOT-01 | 2 | Esqueleto FastAPI + worker y `openapi.yaml` v1 | Aprobado por G5 | PLT-07 |
| NOT-02 | 3 | Dominio con TDD: campaña (criterios, plantilla de mensaje, estados), cálculo de avance y throughput | Pruebas unitarias con el padrón mockeado | — |
| NOT-03 ⭐ | 4 | `POST /campanas`: consulta `/productores` del padrón paginando y encola 1 mensaje por destinatario | 100 000 mensajes encolados sin pérdida | PAD-11 |
| NOT-04 | 4 | Worker: consume la cola, envía por SMTP a Mailpit, confirma (*ack*) y reintenta con *dead-letter queue* | Matar un worker no pierde mensajes | PLT-13 |
| NOT-05 | 4 | `GET /campanas/{id}`: total, enviados, fallidos, mensajes/s | Consumido por el tablero | NOT-03 |
| NOT-06 | 4 | Pact como **consumidor** del padrón | Pact verificado por G2 | PLT-17 |
| NOT-07 | 4 | Cliente del padrón con timeout, reintentos y circuit breaker | Padrón caído → campaña "en espera", sin 500 | EVT-05 |

## Tareas · datos y transversales de G4

| ID | Mód. | Tarea | Criterio de aceptación | Depende de |
|----|:----:|-------|------------------------|------------|
| DAT-01 ⭐ | 4 | Generador de datos sintéticos: 3 CSV de "ministerios" con formatos distintos y errores intencionales (tildes, apellidos juntos, typos, DNI faltante) | `python -m generador --personas 100000 --duplicados 15%` | — |
| DAT-02 | 4 | Catálogo de ubigeos del INEI en `data/ubigeo/` con su fuente y licencia documentadas | Archivo + README | — |
| EVT-12 | 5 | Workflows de CI (pip/pytest) para eventos y notificaciones | Required checks | PLT-18 |
| EVT-13 | 6 | pylint, mypy (`--strict` en `domain`) y ruff en CI | Jobs en verde | — |
| EVT-14 | 6 | Refactorizar los 3 peores *code smells* por servicio | PR `refactor(eventos):` / `refactor(notificaciones):` con métricas | PLT-23 |
| EVT-15 | 6 | Mutation testing con mutmut en `domain` | Mutation score ≥ 60 % | EVT-06, NOT-02 |
| EVT-16 | 7 | pip-audit sin vulnerabilidades altas | Reporte en CI | PLT-24 |
| EVT-17 ⭐ | 7 | Locust: carga sobre `/eventos`; experimento de escalabilidad con 1, 3 y 5 workers de notificaciones | Gráfico de mensajes/s vs. réplicas | NOT-04 |
| EVT-18 | 7 | SLIs: latencia, errores, tiempo de entrega de campaña, profundidad de cola | Visibles en Grafana | PLT-26 |
| EVT-19 | 8 | Participar en la simulación de incidente y en el postmortem | Acciones asignadas al grupo cerradas | PLT-28 |
