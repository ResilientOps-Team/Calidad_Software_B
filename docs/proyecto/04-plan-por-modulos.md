# 4. Plan por módulos

Cada módulo del [temario](../../temario_curso.md) produce entregables **en los 4 stacks** y queda
cerrado con un milestone en GitHub y un tag de versión. La columna "Evidencia" es lo que se
muestra en la sustentación para demostrar progreso real.

Leyenda: **L** = lidera / prepara la base, **E** = ejecuta en su componente.

## Resumen

```mermaid
flowchart LR
    M1["M1 · S1<br/>Calidad y deuda"] --> M2["M2 · S2–3<br/>Git/GitHub"] --> M3["M3 · S4–5<br/>TDD"] --> M4["M4 · S6–7<br/>Integración/E2E/BDD"]
    M4 --> M5["M5 · S8–9<br/>CI/CD"] --> M6["M6 · S10–11<br/>Estático y refactor"] --> M7["M7 · S12–13<br/>Seguridad, carga, SLOs"] --> M8["M8 · S14<br/>Postmortem y cierre"]
```

| Módulo | Semanas | Hito al cierre | Versión |
|--------|:-------:|----------------|:-------:|
| M1 | 1 | Criterios de calidad, costos y registro de deuda técnica | `v0.1.0` |
| M2 | 2–3 | Repositorio gobernado: protección, CODEOWNERS, plantillas, contratos OpenAPI | `v0.2.0` |
| M3 | 4–5 | Dominio de cada servicio con TDD y cobertura ≥ 70 % (chasis ≥ 80 %) | `v0.3.0` |
| M4 | 6–7 | Servicios integrados, contratos verificados y escenarios BDD/E2E en verde | `v0.4.0` |
| M5 | 8–9 | Pipeline CI/CD completo con quality gates y releases automáticos | `v0.5.0` |
| M6 | 10–11 | SonarCloud sin bloqueantes, refactorizaciones medidas, mutation score | `v0.6.0` |
| M7 | 12–13 | Seguridad de dependencias, carga, sanitizers, SLOs en Grafana | `v0.7.0` |
| M8 | 14 | DoD aplicada, simulación de incidente y postmortem | `v1.0.0` |

---

## Módulo 1 · Semana 1 — Fundamentos de calidad y costo de la no-calidad

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| Criterios ISO/IEC 25010, requisitos, defectos, costos e indicadores (**hecho**) | L | | | | | `docs/criterios-calidad-costos/` |
| Registro de deuda técnica (origen, medición, priorización) | L | E | E | E | E | `docs/criterios-calidad-costos/05-deuda-tecnica.md` + issues `tipo:deuda` |
| Requisitos de calidad específicos de cada servicio | | E | E | E | E | Sección "Calidad" en el README de cada servicio |
| Branch protection en `main` y plantillas de issue/PR | L | | | | | Captura de reglas + `.github/` |

## Módulo 2 · Semanas 2–3 — Git/GitHub avanzado y flujo colaborativo

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| Estrategia de ramas documentada (GitHub Flow + ramas cortas) | L | | | | | `CONTRIBUTING.md` |
| CODEOWNERS y equipos de GitHub | L | | | | | `.github/CODEOWNERS`, PRs bloqueados sin dueño |
| Conventional Commits verificados en CI (commitlint) | L | | | | | Workflow `commits.yml` |
| Renombrar `service-a` y crear el esqueleto de cada servicio desde `service-template` | L | E | E | E | E | PR por servicio |
| Contrato OpenAPI de cada servicio | | E | E | E | | `services/*/api/openapi.yaml` revisado por el consumidor |
| Estándares del chasis (`ESTANDAR.md` por aspecto) | L | E | E | E | E | `chassis/cross-cutting/*/ESTANDAR.md` |
| ADR 0001–0007 | L | E | E | E | | `docs/adr/` |
| Ejercicio de resolución de conflictos (dos grupos editan el mismo estándar) | L | E | E | E | E | PR con conflicto resuelto y explicado |

## Módulo 3 · Semanas 4–5 — Pruebas unitarias y TDD

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| Kata TDD en su stack con un problema del dominio (ver abajo) | E | E | E | E | E | Historial de commits `test:` (rojo) → `feat:` (verde) → `refactor:` |
| Lógica de dominio del servicio construida con TDD | | E | E | E | E | `src/domain` + `tests/` |
| Librería del chasis de su stack (health, logs JSON, traceparent, errores) | | E | E | E | E | `chassis/libs/<stack>` con pruebas |
| Mocks/stubs de dependencias externas | | E | | E | E | Mockito, `unittest.mock`/`respx`, `mocktail` |
| Medición de cobertura | L | E | E | E | E | JaCoCo, gcovr, `pytest-cov`, `flutter test --coverage` |
| Prueba de conformidad del chasis (escrita con TDD) | L | | | | | `chassis/tests/` |

Katas propuestas (todas relacionadas con el video):

| Stack | Kata |
|-------|------|
| Java (G2) | Validador del dígito verificador del DNI peruano |
| C++ (G3) | Distancia Jaro-Winkler y normalización de nombres ("DE LA CRUZ" / "Dela Cruz") |
| Python (G4) | Derivar distrito, provincia y región a partir de un código de ubigeo |
| Dart (G5) | Semáforo de indicadores (verde/ámbar/rojo según umbral del SLO) |
| G1 | Validador del formato de log JSON del estándar |

## Módulo 4 · Semanas 6–7 — Integración, E2E y BDD

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| `docker-compose` con todo el sistema + BD de 3 nodos + broker | L | | | | | `deploy/docker-compose.yml` |
| Pruebas de integración con BD real (Testcontainers) | | E | | E | | Tests `*IT` / `tests/integration` |
| Contract testing (Pact): padrón → motor, notificaciones → padrón, tablero → gateway | L | E | E | E | E | Pacts verificados en CI |
| BDD con Gherkin en cada stack | | Cucumber-JVM | fixtures + CTest | Behave | `integration_test` | `features/*.feature` |
| Suite E2E del flujo completo (CU-01 → CU-06) | L | E | E | E | E | `e2e/` ejecutándose contra el compose |
| Generador de datos sintéticos | | | | L | | `data/generador/` |

## Módulo 5 · Semanas 8–9 — CI/CD

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| Workflows reutilizables por stack | L | | | | | `chassis/build-logic/ci/` |
| Pipeline por servicio con filtros por ruta | L | E | E | E | E | `setup-java`+Maven, CMake/CTest, pip/pytest, `flutter-action` |
| Quality gates: build, pruebas, cobertura mínima, lint, conformidad del chasis | L | E | E | E | E | PR bloqueado si falla un gate |
| Imágenes Docker publicadas en GHCR | L | E | E | E | E | Paquetes en GitHub |
| Versionado semántico por servicio y CHANGELOG automático (release-please) | L | E | E | E | E | Tags `padron-v0.5.0`, etc. |
| Job E2E nocturno levantando el compose completo | L | | | | | Ejecución programada |

## Módulo 6 · Semanas 10–11 — Análisis estático, métricas y refactorización

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| Linters en CI | L | Checkstyle, PMD, SpotBugs | clang-tidy, cppcheck | pylint, mypy, ruff | `dart analyze` | Jobs de lint |
| SonarCloud del monorepo (un proyecto por servicio) | L | E | E | E | E | Quality gate de Sonar en los PRs |
| Complejidad ciclomática ≤ 10 por función | | E | E | E | E | Reporte Sonar / lizard |
| Refactorización de los 3 peores *code smells* por servicio (antes/después) | | E | E | E | E | PR `refactor:` con métricas |
| Mutation testing | | PIT | Mull | mutmut | `mutation_test` | Mutation score ≥ 60 % en dominio |
| Actualización de la deuda técnica con datos de Sonar | L | E | E | E | E | `05-deuda-tecnica.md` |

## Módulo 7 · Semanas 12–13 — Seguridad, performance y observabilidad

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| Dependabot + escaneo (Trivy a imágenes, OWASP Dependency-Check, pip-audit) | L | E | E | E | E | 0 vulnerabilidades críticas/altas abiertas |
| SBOM por imagen (Syft) y secret scanning | L | | | | | Artefacto en el release |
| Sanitizers (ASan/UBSan) y Valgrind en CI | | | L | | | Job `cpp-sanitizers` sin errores |
| Pruebas de carga | L (k6) | Gatling | Google Benchmark | Locust | — | Reporte: p95 ≤ 300 ms, throughput de campañas |
| Escalabilidad horizontal: 1 vs 3 vs 5 workers de notificaciones | | | | E | | Gráfico de mensajes/s |
| Logging estructurado y trazas de punta a punta | L | E | E | E | E | Mismo `trace_id` visible en los 4 servicios |
| SLIs/SLOs y tableros Grafana | L | E | E | E | E | `deploy/observability/`, panel de SLO en la app |

SLOs propuestos: disponibilidad del gateway ≥ 99 %; p95 de `/api/v1/*` ≤ 300 ms; 99 % de los
mensajes de una campaña entregados en < 60 s; 0 errores 5xx al caer un nodo de BD.

## Módulo 8 · Semana 14 — Procesos, cultura DevOps y postmortems

| Entregable | G1 | G2 | G3 | G4 | G5 | Evidencia |
|------------|:--:|:--:|:--:|:--:|:--:|-----------|
| Definition of Done común (ver abajo) aplicada en la plantilla de PR | L | E | E | E | E | Checklist en cada PR |
| Simulación de incidente: caída del nodo centro "Lima" + réplica de servicio | L | E | E | E | E | Runbook y registro de la simulación |
| Postmortem sin culpa | L | E | E | E | E | `docs/postmortems/AAAA-MM-DD-*.md` |
| Indicadores finales del módulo 1 recalculados | L | E | E | E | E | `04-indicadores-de-calidad.md` actualizado |
| Checklist de cierre del curso | L | E | E | E | E | `06-sustentacion-y-evidencias.md` marcado |

## Definition of Done común

Un issue está **Hecho** solo si:

- [ ] El código está en `main` mediante un PR aprobado por el CODEOWNER.
- [ ] Todas las pruebas pasan en CI y la cobertura del componente no baja del umbral.
- [ ] Lint y quality gate de SonarCloud en verde.
- [ ] El servicio sigue pasando la prueba de conformidad del chasis.
- [ ] Si cambió una API: `openapi.yaml` actualizado y pacts verificados.
- [ ] Logs, métricas y trazas presentes en lo nuevo.
- [ ] Sin secretos ni datos personales reales.
- [ ] Documentación (README del servicio / ADR) actualizada si aplica.
