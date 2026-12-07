# Requisitos de calidad · G2 · padron-ciudadano

Tarea **PAD-01**. Concreta, para el servicio de G2, los requisitos generales de
[01-criterios-y-requisitos-de-calidad.md](../01-criterios-y-requisitos-de-calidad.md) (modelo
ISO/IEC 25010). Cada requisito indica cómo se mide y qué tarea del backlog lo verifica
([05-tareas/g2-padron-ciudadano.md](../../proyecto/05-tareas/g2-padron-ciudadano.md)).

Umbrales clave del criterio de aceptación de PAD-01:

| Umbral | Valor |
|--------|-------|
| Cobertura de pruebas del servicio | **≥ 70 %** (≥ 80 % en `chassis/libs/java`) |
| Latencia de las APIs | **p95 ≤ 300 ms** |
| Duplicados con el mismo DNI | **0** |

## padron-ciudadano

| ID | ISO/IEC 25010 | Requisito | Umbral | Cómo se mide | Verifica | Concreta |
|----|---------------|-----------|--------|--------------|----------|----------|
| RNF-PAD-01 | Mantenibilidad (capacidad de prueba) | Cobertura de líneas del servicio | ≥ 70 % | JaCoCo en `mvn verify`; el workflow reutilizable falla el build si baja | PAD-06, PAD-08, PAD-17 | RNF-MAN-02 |
| RNF-PAD-02 | Mantenibilidad (capacidad de prueba) | Cobertura de líneas de `chassis/libs/java` | ≥ 80 % | JaCoCo (`jacoco:check`) en el build de la librería | PAD-05, PAD-08 | RNF-MAN-01 |
| RNF-PAD-03 | Adecuación funcional (corrección) | Ninguna persona queda duplicada con el mismo DNI en el padrón | 0 duplicados con DNI igual | Prueba de dominio (regla de fusión) + restricción única de BD + `GET /api/v1/calidad-datos` | PAD-06, PAD-09, PAD-12, PAD-13 | — |
| RNF-PAD-04 | Eficiencia (comportamiento temporal) | Latencia de `GET /api/v1/ciudadanos` y `GET /api/v1/productores` con 50 usuarios concurrentes | p95 ≤ 300 ms | Gatling; histograma `http_request_duration_seconds` | PAD-22, PAD-23 | RNF-EFI-01 |
| RNF-PAD-05 | Eficiencia (capacidad) | Importar un lote grande sin errores | 10 000 registros sin errores | Prueba de integración de `POST /api/v1/importaciones` | PAD-09 | — |
| RNF-PAD-06 | Eficiencia (capacidad) | Filtrar productores por cultivo y región | 100 000 productores en < 1 s | Prueba de integración con datos sintéticos (`data/generador`) | PAD-11 | — |
| RNF-PAD-07 | Fiabilidad (tolerancia a fallos) | Si `motor-coincidencias` no responde, la importación queda "pendiente" | 0 respuestas 5xx; el circuito abre tras 5 fallos | Cliente con timeout ≤ 2 s, un reintento y circuit breaker (Resilience4j); pruebas con el motor caído | PAD-15 | RNF-FIA-02 |
| RNF-PAD-08 | Fiabilidad (disponibilidad) | `GET /health` y `GET /ready` con el formato del chasis | 200 en < 200 ms | Prueba de API; `HEALTHCHECK` del Dockerfile; prueba de conformidad (PLT-11) | PAD-05 | RNF-FIA-01 |
| RNF-PAD-09 | Mantenibilidad (analizabilidad) | `trace_id` W3C en cada respuesta de error y en cada línea de log; `traceparent` en las llamadas al motor | 100 % | Pruebas de `traceparent`; logs JSON | PAD-05, PAD-15 | RNF-MAN-03 |
| RNF-PAD-10 | Usabilidad (protección contra errores) | Errores en *Problem Details* (RFC 9457) con `trace_id` | 100 % de respuestas 4xx/5xx | Pruebas de API + prueba de conformidad | PAD-05 | — |
| RNF-PAD-11 | Seguridad (confidencialidad) | Las APIs `/api/v1/*` exigen JWT con rol válido | 100 % de endpoints no públicos | Contrato (`bearerAuth`) + pruebas de seguridad | PAD-05 | RNF-SEG-01 |
| RNF-PAD-12 | Compatibilidad (interoperabilidad) | La API implementada coincide con `api/openapi.yaml` y con los pacts | 0 diferencias; pacts verificados en ambos sentidos | Pact-JVM (consumidor del motor, proveedor para `notificaciones`) | PAD-03, PAD-14 | — |
| RNF-PAD-13 | Adecuación funcional (trazabilidad) | Cada dato del ciudadano conserva de qué fuente vino | 100 % de los ciudadanos con al menos un `RegistroFuente` | `GET /api/v1/ciudadanos/{id}` devuelve el linaje; escenario BDD | PAD-10, PAD-16 | — |
| RNF-PAD-14 | Mantenibilidad (modificabilidad) | Calidad del dominio | Mutation score ≥ 60 % en `domain` | PIT en CI | PAD-20 | — |

## Requisitos de código y de seguridad

| ID | Requisito | Umbral | Verifica | Concreta |
|----|-----------|--------|----------|----------|
| RNF-PAD-15 | Análisis estático sin errores bloqueantes | 0 en Checkstyle, PMD y SpotBugs | PAD-18 | — |
| RNF-PAD-16 | Sin vulnerabilidades altas en las dependencias | 0 con CVSS ≥ 7 (OWASP Dependency-Check) | PAD-21 | — |
| RNF-PAD-17 | Sin secretos en el código; configuración solo por variables `ATED_*` | 0 hallazgos | Revisión de PR, secret scanning | RNF-SEG-02 |
| RNF-PAD-18 | Sin datos personales reales: los ejemplos y las pruebas usan datos sintéticos | 0 datos reales | `data/generador`, revisión de PR | — |
| RNF-PAD-19 | Complejidad ciclomática por método | ≤ 10 | PMD / SonarCloud | — |

## Estado de verificación

| Requisito | Estado | Evidencia |
|-----------|--------|-----------|
| RNF-PAD-01 … RNF-PAD-19 | Definidos | Este documento; se actualiza la columna de estado conforme se cierren las tareas PAD |

Los umbrales se revisan cada iteración junto con los del documento general.
