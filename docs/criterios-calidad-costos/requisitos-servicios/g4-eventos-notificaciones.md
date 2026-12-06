# Requisitos de calidad · G4 · eventos-trazabilidad y notificaciones

Tarea **EVT-01**. Concreta, para los dos servicios de G4, los requisitos generales de
[01-criterios-y-requisitos-de-calidad.md](../01-criterios-y-requisitos-de-calidad.md) (modelo
ISO/IEC 25010). Cada requisito indica cómo se mide y qué tarea del backlog lo verifica.

Umbrales clave del criterio de aceptación de EVT-01:

| Umbral | Valor |
|--------|-------|
| Cobertura de pruebas por servicio | **≥ 70 %** |
| Latencia de las APIs | **p95 ≤ 300 ms** |
| Entrega de una campaña | **99 % de los mensajes en < 60 s** |

## eventos-trazabilidad

| ID | ISO/IEC 25010 | Requisito | Umbral | Cómo se mide | Verifica | Concreta |
|----|---------------|-----------|--------|--------------|----------|----------|
| RNF-EVT-01 | Mantenibilidad (capacidad de prueba) | Cobertura de líneas y ramas del servicio | ≥ 70 % | `pytest-cov` con `--cov-fail-under=70` (falla el build si baja) | EVT-02, EVT-12 | RNF-MAN-02 |
| RNF-EVT-02 | Eficiencia (comportamiento temporal) | Latencia de `POST /api/v1/eventos`, `GET /api/v1/eventos/{id}` y `GET /api/v1/indicadores` | p95 ≤ 300 ms | Humo en pytest (`-m rendimiento`); carga con Locust | EVT-17, EVT-18 | RNF-EFI-01 |
| RNF-EVT-03 | Adecuación funcional (completitud) | Un evento de 7 campos se enriquece con datos derivados | ≥ 20 datos derivados, sin nulos dentro del Perú | Prueba de API `test_evento_aspirina_en_puno_vuelve_enriquecido` | EVT-07 | — |
| RNF-EVT-04 | Mantenibilidad (analizabilidad) | `trace_id` W3C en cada respuesta, log y mensajes `evento.registrado` | 100 % | Pruebas de `traceparent`; cabecera en RabbitMQ | EVT-05, EVT-10 | RNF-MAN-03 |
| RNF-EVT-05 | Usabilidad (protección contra errores) | Errores en *Problem Details* (RFC 9457) con `trace_id` | 100 % de respuestas 4xx/5xx | Pruebas de API + contrato `api/openapi.yaml` | EVT-03, EVT-05 | — |
| RNF-EVT-06 | Fiabilidad (disponibilidad) | `GET /health` responde con el formato del chasis | 200 en < 200 ms | Prueba de API; `HEALTHCHECK` del Dockerfile; conformidad | EVT-05 | RNF-FIA-01 |
| RNF-EVT-07 | Mantenibilidad (modificabilidad) | Calidad del dominio | mutation score ≥ 60 %; `mypy --strict` en `domain` sin errores | mutmut; mypy en CI | EVT-13, EVT-15 | — |
| RNF-EVT-08 | Compatibilidad (interoperabilidad) | La API implementada coincide con el contrato | 0 diferencias entre `api/openapi.yaml` y la app | `tests/contrato/test_openapi.py` | EVT-03 | — |
| RNF-EVT-09 | Fiabilidad (tolerancia a fallos) | Al caer un nodo de la BD no hay errores | 0 respuestas 5xx | Simulación de caída de `nodo-centro` | EVT-09, EVT-19 | — |
| RNF-EVT-10 | Seguridad (confidencialidad) | APIs `/api/v1/*` exigen JWT | 100 % de endpoints no públicos | Contrato (`bearerAuth`) + prueba de conformidad | EVT-05 (PLT-15) | RNF-SEG-01 |

## notificaciones (+ worker)

| ID | ISO/IEC 25010 | Requisito | Umbral | Cómo se mide | Verifica | Concreta |
|----|---------------|-----------|--------|--------------|----------|----------|
| RNF-NOT-01 | Eficiencia (comportamiento temporal) | Tiempo de entrega de una campaña (desde `POST /campanas` hasta el envío SMTP) | 99 % de los mensajes en < 60 s | SLI de tiempo de entrega en Grafana; experimento Locust con 1, 3 y 5 workers | EVT-17, EVT-18 | — |
| RNF-NOT-02 | Mantenibilidad (capacidad de prueba) | Cobertura de líneas y ramas del servicio y del worker | ≥ 70 % | `pytest-cov --cov-fail-under=70` | NOT-01, EVT-12 | RNF-MAN-02 |
| RNF-NOT-03 | Fiabilidad (recuperabilidad) | Matar un worker no pierde mensajes | 0 mensajes perdidos | *ack* manual + DLQ; prueba matando un contenedor | NOT-04 | — |
| RNF-NOT-04 | Fiabilidad (tolerancia a fallos) | Padrón caído → campaña "en espera" | 0 respuestas 5xx; circuito abre tras 5 fallos | Cliente con timeout ≤ 2 s, 3 reintentos y circuit breaker; pruebas con `respx` | NOT-07 | RNF-FIA-02 |
| RNF-NOT-05 | Eficiencia (comportamiento temporal) | Latencia de `POST /campanas` y `GET /campanas/{id}` | p95 ≤ 300 ms | Locust | EVT-17 | RNF-EFI-01 |
| RNF-NOT-06 | Eficiencia (capacidad) | Encolar campañas grandes sin pérdida | 100 000 mensajes encolados | Prueba de integración contra RabbitMQ | NOT-03 | — |
| RNF-NOT-07 | Eficiencia (escalabilidad) | El throughput crece al agregar workers | mensajes/s con 3 workers > 2 × el de 1 worker | Gráfico mensajes/s vs. réplicas | EVT-17 | — |
| RNF-NOT-08 | Mantenibilidad (analizabilidad) | `traceparent` propagado de la API a cada mensaje y al log del worker | 100 % | Cabeceras AMQP + logs JSON | NOT-04, EVT-05 | RNF-MAN-03 |

## Requisitos comunes a ambos servicios

| ID | Requisito | Umbral | Verifica | Concreta |
|----|-----------|--------|----------|----------|
| RNF-G4-01 | Sin vulnerabilidades altas o críticas en dependencias | 0 (pip-audit) | EVT-16 | — |
| RNF-G4-02 | Sin secretos en el código; configuración solo por variables `ATED_*` | 0 hallazgos | Revisión de PR, secret scanning | RNF-SEG-02 |
| RNF-G4-03 | Complejidad ciclomática por función | ≤ 10 | ruff / pylint / Sonar | — |
| RNF-G4-04 | Lint sin errores (ruff, pylint, mypy) | 0 errores | EVT-13 | — |

## Estado de verificación

| Requisito | Estado | Evidencia |
|-----------|--------|-----------|
| RNF-EVT-01 | Se mide | `services/eventos-trazabilidad/pyproject.toml` (`--cov-fail-under=70`) |
| RNF-EVT-02 | Se mide en humo | `tests/calidad/test_latencia.py` (en proceso, sin red); falta Locust (EVT-17) |
| RNF-EVT-03 | Se mide | `tests/api/test_api.py` (22 datos derivados) |
| RNF-EVT-04 | Parcial | `traceparent` en respuestas y en la cabecera de `evento.registrado` (`tests/integracion/test_api_rabbitmq.py`, EVT-10); faltan logs JSON (EVT-05) |
| RNF-EVT-05 | Se mide | `tests/api/test_api.py` + `tests/contrato/test_openapi.py` |
| RNF-EVT-06 | Se mide | `test_health_cumple_estandar_del_chasis` + `HEALTHCHECK` |
| RNF-EVT-07 | Parcial | `mypy --strict` configurado para `domain`; mutmut pendiente (EVT-15) |
| RNF-EVT-08 | Se mide | `tests/contrato/test_openapi.py` |
| RNF-EVT-09, RNF-EVT-10 | Pendiente | Bloqueados por PLT-13/14/15 |
| RNF-NOT-* | Pendiente | El servicio `notificaciones` aún no existe (NOT-01) |

Los umbrales se revisan cada iteración junto con los del documento general.
