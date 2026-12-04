# G1 · Plataforma y DevOps

**Misión:** que los otros cuatro grupos puedan construir, probar, integrar y desplegar sin
fricción, y que todos usen el mismo "enchufe estándar".

**Dueño de:** `.github/`, `chassis/build-logic`, `chassis/cross-cutting`, `chassis/infrastructure`,
`chassis/tests`, `deploy/`, `e2e/` (arnés), `docs/adr`, `docs/postmortems`.

| ID | Mód. | Tarea | Criterio de aceptación | Depende de |
|----|:----:|-------|------------------------|------------|
| PLT-01 | 1 | Branch protection en `main` | PR obligatorio, 1 aprobación, CODEOWNERS obligatorio, checks obligatorios, sin force-push | — |
| PLT-02 | 1 | Plantillas de issue (bug, tarea, deuda técnica, incidente) y de PR con la DoD | `.github/ISSUE_TEMPLATE/*`, `pull_request_template.md` | — |
| PLT-03 | 1 | Registro de deuda técnica: origen (deliberada/accidental), medición (horas de remediación, SQALE), priorización (impacto × esfuerzo) | `docs/criterios-calidad-costos/05-deuda-tecnica.md` + etiqueta `tipo:deuda` | — |
| PLT-04 | 2 | `CONTRIBUTING.md`: GitHub Flow, nombres de ramas, Conventional Commits, ámbitos | Revisado por un miembro de cada grupo | — |
| PLT-05 | 2 | `CODEOWNERS` y equipos de GitHub (g1…g5) | Un PR a `services/motor-coincidencias` pide revisión a G3 automáticamente | PLT-01 |
| PLT-06 | 2 | commitlint en CI | Un commit `arreglo cosas` hace fallar el check | PLT-04 |
| PLT-07 | 2 | Renombrar `service-a` → `padron-ciudadano` y crear las carpetas de los 5 componentes desde `service-template` | Estructura de la sección 2.5 en `main` | — |
| PLT-08 | 2 | `ESTANDAR.md` de cada aspecto del chasis (health, métricas, logs, trazas, errores, seguridad, config, circuit breaker, discovery) | Aprobado por los 4 grupos de stack | — |
| PLT-09 | 2 | ADR 0001–0007 | `docs/adr/` con contexto, decisión y consecuencias | — |
| PLT-10 | 2 | Ejercicio guiado de conflicto de merge entre dos grupos | PR con conflicto resuelto y explicación en la descripción | PLT-08 |
| PLT-11 ⭐ | 3 | Prueba de conformidad del chasis (con TDD): verifica `/health`, `/ready`, `/metrics`, formato de log JSON, propagación de `traceparent` y errores RFC 9457 contra una URL | `python -m conformidad http://servicio:puerto` devuelve 0/1; tests propios ≥ 80 % | PLT-08 |
| PLT-12 | 3 | Kata TDD: validador de línea de log JSON | Historial rojo → verde → refactor | — |
| PLT-13 ⭐ | 4 | `deploy/docker-compose.yml`: CockroachDB 3 nodos + HAProxy, RabbitMQ, Mailpit, gateway Traefik, 5 componentes | `docker compose up` levanta todo; `/health` de cada servicio en 200 | PLT-07 |
| PLT-14 | 4 | Script de inicialización de BD (bases lógicas, usuarios, factor de replicación 3) | Al apagar un nodo, `SELECT` y `INSERT` siguen funcionando | PLT-13 |
| PLT-15 | 4 | Gateway: rutas `/api/v1/*` y validación de JWT; emisor de tokens de desarrollo | Sin token → 401 en APIs no públicas | PLT-13 |
| PLT-16 | 4 | Arnés E2E en `e2e/` (Behave) que levanta el compose y ejecuta los `.feature` de todos los grupos | `make e2e` ejecuta CU-01 → CU-06 | PLT-13 |
| PLT-17 | 4 | Pact Broker (o pacts como artefactos) y verificación en CI | Un cambio incompatible en el proveedor rompe el build | — |
| PLT-18 | 5 | Workflows reutilizables (`workflow_call`) para Java, C++, Python y Flutter | Cada servicio los usa con < 20 líneas de YAML | PLT-07 |
| PLT-19 | 5 | Quality gates obligatorios: build, tests, cobertura mínima, lint, conformidad | Configurados como *required checks* | PLT-11, PLT-18 |
| PLT-20 | 5 | Imágenes Docker multi-etapa base por stack y publicación en GHCR | Usuario no root, `HEALTHCHECK`, tags por versión | PLT-18 |
| PLT-21 | 5 | release-please en modo monorepo (versión por servicio + CHANGELOG) | Tag `motor-coincidencias-v0.5.0` creado automáticamente | PLT-06 |
| PLT-22 | 5 | Job E2E nocturno contra el compose completo | Ejecución programada visible en Actions | PLT-16 |
| PLT-23 | 6 | SonarCloud: organización, un proyecto por servicio, quality gate en PRs | Comentario de Sonar en cada PR | PLT-18 |
| PLT-24 | 7 | Dependabot, Trivy, secret scanning y SBOM (Syft) | 0 críticas/altas abiertas; SBOM adjunto al release | PLT-20 |
| PLT-25 | 7 | Script k6 de carga sobre el gateway | Reporte p95 y tasa de errores por endpoint | PLT-13 |
| PLT-26 ⭐ | 7 | Prometheus + Grafana: tablero por servicio, panel de SLOs y *burn rate* | `deploy/observability/` versionado | PLT-13 |
| PLT-27 | 7 | Agregación de logs (Loki opcional) y búsqueda por `trace_id` | Una petición se sigue a través de los 4 servicios | PLT-26 |
| PLT-28 ⭐ | 8 | Runbook y simulación de incidente: caída de `nodo-centro` y de una réplica | Guion probado al menos 1 vez antes de la sustentación | PLT-14 |
| PLT-29 | 8 | Plantilla y facilitación del postmortem sin culpa | `docs/postmortems/` con línea de tiempo, causas y acciones | PLT-28 |
| PLT-30 | 8 | Recalcular los indicadores del módulo 1 con datos reales del repositorio | `04-indicadores-de-calidad.md` actualizado | — |
