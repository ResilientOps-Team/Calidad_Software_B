# G5 · Tablero de Control (Flutter / Dart)

**Misión:** la capa superior de la pirámide del video: "tableros de control que cualquier
autoridad necesita para tomar decisiones". La app muestra lo que hacen los otros servicios y es la
cara visible de la sustentación.

**Dueño de:** `services/app-tablero`, `chassis/libs/dart`.
**Stack:** Flutter 3 (web), Dart, `http`/`dio`, `flutter_test`, `mocktail`, `integration_test`,
`dart analyze` + `flutter_lints`/`very_good_analysis`, `mutation_test`, `flutter-action` en CI.

## Pantallas

| Pantalla | Caso de uso | Fuente de datos |
|----------|-------------|-----------------|
| Inicio de sesión (rol: funcionario / autoridad / operador) | — | gateway (JWT de desarrollo) |
| Padrón: búsqueda por DNI y linaje de fuentes | CU-02 | padrón |
| Calidad de datos: duplicados, inconsistencias, completitud | CU-03 | padrón |
| Indicadores por región / provincia / distrito (tabla + mapa o barras) | CU-05 | eventos |
| Campañas: crear "productores de fresa de La Libertad" y ver el avance en vivo | CU-06 | notificaciones |
| Estado de la plataforma: servicios, 3 nodos de BD, semáforo de SLOs | CU-07 | `/health` vía gateway, Prometheus |

## Tareas

| ID | Mód. | Tarea | Criterio de aceptación | Depende de |
|----|:----:|-------|------------------------|------------|
| APP-01 | 1 | Requisitos de calidad de la app (accesibilidad, tiempo de carga, cobertura) | Umbrales: cobertura ≥ 70 %, 0 issues de `dart analyze`, carga < 3 s | — |
| APP-02 | 2 | Proyecto Flutter web en `services/app-tablero` con capas `api/application/domain` (presentación aparte) | `flutter test` pasa en local | PLT-07 |
| APP-03 | 2 | Revisar y aprobar como consumidor los `openapi.yaml` de padrón, eventos y notificaciones | Aprobaciones en los PRs de contrato | PAD-03, EVT-03, NOT-01 |
| APP-04 | 3 | Kata TDD: semáforo de indicadores (verde/ámbar/rojo según umbral del SLO) | Historial rojo → verde → refactor | — |
| APP-05 | 3 | `chassis/libs/dart`: cliente HTTP con `traceparent`, manejo de errores RFC 9457, reintentos, logs JSON | Pruebas unitarias ≥ 80 % | PLT-08 |
| APP-06 | 3 | Modelos y repositorios con TDD contra mocks (`mocktail`) generados desde los contratos | Cobertura ≥ 70 % | APP-03 |
| APP-07 | 3 | Widget tests de cada pantalla con datos de ejemplo | Un test por estado: cargando, vacío, error, datos | APP-06 |
| APP-08 ⭐ | 4 | Pantallas conectadas a los servicios reales vía gateway | Recorrido CU-02, CU-03, CU-05, CU-06 sin datos simulados | PLT-15 |
| APP-09 ⭐ | 4 | Pantalla de estado de la plataforma (servicios + nodos + SLOs) | Al apagar `nodo-centro` se pone en ámbar y el resto sigue en verde | PLT-14 |
| APP-10 | 4 | Pact como **consumidor** del gateway (padrón/eventos/notificaciones) — o validación de respuestas contra OpenAPI si Pact para Dart no es viable | Contrato verificado en CI | PLT-17 |
| APP-11 | 4 | BDD/E2E con `integration_test`: escenarios en Gherkin para CU-02 y CU-06 | Ejecución en CI con Chrome headless | APP-08 |
| APP-12 | 4 | Dockerfile (build web → Nginx no root) | Servido en `:8090` desde el compose | PLT-20 |
| APP-13 | 5 | Workflow de CI con `flutter-action` usando el workflow reutilizable | Required check en los PRs de la app | PLT-18 |
| APP-14 | 6 | `dart analyze` estricto (`very_good_analysis`) sin issues | Job en verde | — |
| APP-15 | 6 | Refactorizar los 3 peores *code smells* (widgets enormes, lógica en la UI) | PR `refactor(tablero):` con métricas antes/después | PLT-23 |
| APP-16 | 6 | Mutation testing con `mutation_test` en `domain` | Mutation score ≥ 60 % | APP-06 |
| APP-17 | 7 | Auditoría de dependencias (`dart pub outdated`, Dependabot para pub) | 0 dependencias con vulnerabilidades conocidas | PLT-24 |
| APP-18 | 7 | Rendimiento: tamaño del bundle y tiempo de carga (Lighthouse) | Carga < 3 s; reporte guardado | APP-12 |
| APP-19 | 7 | Panel de SLOs dentro de la app leyendo Prometheus | Muestra los 4 SLOs del módulo 7 | PLT-26 |
| APP-20 | 8 | Participar en la simulación de incidente y en el postmortem | Acciones asignadas al grupo cerradas | PLT-28 |
