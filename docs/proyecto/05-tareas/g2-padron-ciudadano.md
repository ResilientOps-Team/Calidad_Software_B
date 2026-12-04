# G2 · Padrón Único de Ciudadanos (Java / Spring Boot)

**Misión:** resolver el problema de "150 bases de datos distintas en un solo ministerio":
importar fuentes heterogéneas y consolidar **una sola identidad por persona**, conservando de qué
fuente vino cada dato.

**Dueño de:** `services/padron-ciudadano`, `chassis/libs/java`.
**Stack:** Java 21, Spring Boot 3, Maven, JUnit 5, Mockito, JaCoCo, Testcontainers, Cucumber-JVM,
Pact-JVM, Checkstyle, PMD, SpotBugs, PIT, Gatling, Flyway.

## Modelo de dominio (propuesta)

- `Ciudadano` (id único, DNI, nombres, apellido paterno, apellido materno, fecha de nacimiento, ubigeo)
- `RegistroFuente` (fuente: MINAGRI/MINSA/PRODUCE, datos crudos, fecha de importación) → pertenece a un `Ciudadano`
- `Productor` (ciudadano + cultivo + hectáreas + ubigeo de la parcela)
- `ReporteCalidadDatos` (registros importados, duplicados fusionados, inconsistencias, % completitud)

## Tareas

| ID | Mód. | Tarea | Criterio de aceptación | Depende de |
|----|:----:|-------|------------------------|------------|
| PAD-01 | 1 | Requisitos de calidad del padrón (sección "Calidad" del README) | Umbrales: cobertura ≥ 70 %, p95 ≤ 300 ms, 0 duplicados con DNI igual | — |
| PAD-02 | 2 | Esqueleto Spring Boot en `services/padron-ciudadano` con capas `api/application/domain` | `mvn verify` pasa en local | PLT-07 |
| PAD-03 | 2 | `openapi.yaml` v1 del padrón | Aprobado por G4 y G5 (consumidores) | — |
| PAD-04 | 3 | Kata TDD: dígito verificador del DNI | Historial rojo → verde → refactor | — |
| PAD-05 | 3 | `chassis/libs/java`: health, métricas (Micrometer), logs JSON, `traceparent`, errores RFC 9457, validación JWT | Pasa la prueba de conformidad PLT-11 | PLT-08 |
| PAD-06 | 3 | Dominio con TDD: reglas de fusión (mismo DNI → misma persona; sin DNI → similitud del motor ≥ 0,92 + fecha de nacimiento) | Pruebas unitarias con el motor mockeado (Mockito) | — |
| PAD-07 | 3 | Parsers de CSV por fuente (cada "ministerio" con formato distinto: columnas, separadores, apellidos juntos) | 3 formatos soportados con pruebas parametrizadas | — |
| PAD-08 | 3 | Cobertura con JaCoCo | ≥ 70 % en el servicio, ≥ 80 % en `libs/java` | PAD-06 |
| PAD-09 ⭐ | 4 | `POST /importaciones` (CSV) y procesamiento por lotes llamando a `/agrupar` del motor | 10 000 registros importados sin errores | PAD-07, MOT-06 |
| PAD-10 | 4 | `GET /ciudadanos/{id}`, `GET /ciudadanos?dni=` con linaje de fuentes | Respuesta incluye la lista de `RegistroFuente` | PAD-09 |
| PAD-11 | 4 | `GET /productores?cultivo=&region=` paginado (consumido por notificaciones) | Filtra 100 000 productores en < 1 s | PAD-09 |
| PAD-12 ⭐ | 4 | `GET /calidad-datos`: duplicados detectados, inconsistencias, completitud | Mostrado por el tablero (APP) | PAD-09 |
| PAD-13 | 4 | Persistencia en CockroachDB con Flyway; pruebas de integración con Testcontainers | Tests `*IT` pasan en CI | PLT-14 |
| PAD-14 | 4 | Pact como **consumidor** de `motor-coincidencias` y como **proveedor** para `notificaciones` | Pacts verificados en ambos sentidos | PLT-17 |
| PAD-15 | 4 | Cliente del motor con timeout, reintentos y circuit breaker (Resilience4j) | Si el motor cae, la importación se marca "pendiente" y no hay 500 | PAD-05 |
| PAD-16 | 4 | BDD con Cucumber-JVM: "importar dos fuentes con el mismo ciudadano escrito distinto" | `.feature` en verde en CI | PAD-09 |
| PAD-17 | 5 | Workflow de CI con `setup-java` + Maven usando el workflow reutilizable | Required check en los PRs del padrón | PLT-18 |
| PAD-18 | 6 | Checkstyle, PMD y SpotBugs en CI sin errores bloqueantes | Jobs en verde | PLT-23 |
| PAD-19 | 6 | Refactorizar los 3 peores *code smells* reportados por Sonar | PR `refactor(padron):` con métricas antes/después | PLT-23 |
| PAD-20 | 6 | Mutation testing con PIT sobre `domain` | Mutation score ≥ 60 % | PAD-06 |
| PAD-21 | 7 | OWASP Dependency-Check sin vulnerabilidades altas | Reporte en CI | PLT-24 |
| PAD-22 | 7 | Prueba de carga con Gatling sobre `/ciudadanos` y `/productores` | p95 ≤ 300 ms con 50 usuarios concurrentes | PAD-11 |
| PAD-23 | 7 | SLIs del padrón (latencia, errores, duración de importación) exportados | Visibles en Grafana | PLT-26 |
| PAD-24 | 8 | Participar en la simulación de incidente y en el postmortem | Acciones asignadas al grupo cerradas | PLT-28 |
