# Avance de G1 · Plataforma y DevOps

Bitácora de lo que G1 creó y configuró en el repositorio y en la organización
`ResilientOps-Team`. Sirve como evidencia de progreso para la sustentación y como guía para que
los demás grupos sepan qué ya está disponible. El backlog completo está en
[05-tareas/g1-plataforma.md](../05-tareas/g1-plataforma.md).

**Última actualización:** 2026-12-07

## Resumen

| Estado | Tareas | Issues |
|--------|--------|--------|
| Hecho (27 de 30) | PLT-01, PLT-02, PLT-03, PLT-04, PLT-05, PLT-06, PLT-07, PLT-08, PLT-09, PLT-11, PLT-12, PLT-13, PLT-14, PLT-15, PLT-16, PLT-17, PLT-18, PLT-19, PLT-20, PLT-21, PLT-22, PLT-23, PLT-25, PLT-26, PLT-27, PLT-28, PLT-29 | #12 … #20, #22 … #34, #36 … #40 |
| En revisión | PLT-24 (Dependabot y Trivy + SBOM fusionados en los PR #176 y #177; falta cerrar el issue) | #35 |
| Listo para tomar | PLT-10, PLT-30 | #21, #41 |

### Qué ya pueden usar los demás grupos

| Para qué | Dónde | Tarea |
|----------|-------|-------|
| Levantar todo el sistema | `cd deploy && docker compose up -d` ([deploy/README.md](../../../deploy/README.md)) | PLT-13 |
| Base de datos de su servicio | `haproxy:26257`, base y usuario con el nombre del servicio (`ATED_DB_*`) | PLT-14 |
| Pedir un token y llamar a una API | `POST /auth/token` en el gateway (`localhost:8080`) | PLT-15 |
| Dockerfile de su servicio | Copiar `chassis/build-logic/docker/<stack>.Dockerfile` | PLT-20 |
| Publicar su imagen en GHCR | Workflow reutilizable `reutilizable-docker.yml` | PLT-20 |
| CI de su servicio | Workflows reutilizables `reutilizable-<stack>.yml` | PLT-18 |
| Verificar sus contratos | Workflow reutilizable `reutilizable-pact.yml` | PLT-17 |
| Escenarios E2E de su caso de uso | `e2e/features/` con pasos en español, `make e2e` | PLT-16 |
| Ver métricas, SLOs y alertas | Grafana en `localhost:3000` | PLT-26 |
| Probar carga | `deploy/carga/correr-k6.sh` | PLT-25 |
| Seguir una petición por sus logs | Loki en Grafana, búsqueda por `trace_id` | PLT-27 |
| Saber qué exige el CI para fusionar | Quality gates ([chassis/build-logic/ci/README.md](../../../chassis/build-logic/ci/README.md#quality-gates)) | PLT-19 |
| Ver bugs, vulnerabilidades y cobertura de su servicio | [SonarCloud](https://sonarcloud.io/organizations/resilientops-team/projects) ([guía](../../../chassis/build-logic/ci/sonarcloud.md)) | PLT-23 |

## 1. Archivos agregados al repositorio

Rama `chore/plataforma-gobierno-repositorio`, un commit por cambio lógico, en revisión en el
[PR #127](https://github.com/ResilientOps-Team/Calidad_Software_B/pull/127):

| Tarea | Commit | Qué se agregó |
|-------|--------|---------------|
| PLT-02 | `chore(plataforma): agrega plantillas de issues y de pull request con la DoD` | `.github/ISSUE_TEMPLATE/` (bug, tarea, deuda técnica, incidente, `config.yml`) y `.github/pull_request_template.md` con la Definition of Done |
| PLT-03 | `docs(plataforma): agrega registro y priorización de deuda técnica` | `docs/criterios-calidad-costos/05-deuda-tecnica.md`: origen (deliberada/accidental), medición en horas de remediación (SQALE) y priorización impacto × esfuerzo |
| PLT-04 | `docs(plataforma): agrega guía de contribución con GitHub Flow y Conventional Commits` | `CONTRIBUTING.md`: GitHub Flow, nombres de ramas, Conventional Commits y ámbitos |
| PLT-05 | `chore(plataforma): agrega CODEOWNERS por grupo y componente` | `.github/CODEOWNERS`: cada carpeta asignada a su equipo; los estándares del chasis los aprueban G1 y los grupos de stack |
| PLT-06 | `ci(plataforma): valida Conventional Commits en los pull requests` | `.github/workflows/commits.yml` + `commitlint.config.mjs`: el check **Validar mensajes de commit** falla con mensajes como `arreglo cosas` |

### 1.1 PLT-21 · release-please (rama `ci/plataforma-release-please`)

Rama apilada sobre `chore/plataforma-gobierno-repositorio`: necesita el workflow de commitlint
para que su PR tenga el check obligatorio. Se rebasa sobre `main` cuando entre el PR #127.

| Archivo | Qué hace |
|---------|----------|
| `release-please-config.json` | Modo monorepo: los 5 servicios con su `release-type` (maven, simple, python, python, dart), tags `<servicio>-vX.Y.Z`, CHANGELOG con secciones en español y un único PR de release |
| `.release-please-manifest.json` | Versión actual de cada servicio; con `initial-version` el primer release de cada uno es `0.1.0` |
| `.github/workflows/release-please.yml` | Se ejecuta en cada push a `main` (y a mano con *workflow_dispatch*) |
| `CONTRIBUTING.md` § 7 | Cómo se calcula la versión y cómo se publica un release |

Decisiones:

- `bootstrap-sha` apunta al `main` actual para no recorrer el historial anterior al proyecto.
- `bump-minor-pre-major`: antes de `1.0.0` un cambio incompatible sube el *minor*, no el *major*.
- `skip-snapshot` en el padrón (Java) para evitar los PR de versiones `-SNAPSHOT`.
- `initial-version: 0.1.0`: sin un release previo, release-please ignora el `0.0.0` del manifest
  y usa `1.0.0` por defecto. El primer PR de release (#134) propuso `motor-coincidencias 1.0.0`;
  se cerró sin fusionar y se fijó la versión inicial en `0.1.0` (la `1.0.0` es la del cierre, M8).
- La configuración se validó contra el JSON Schema oficial de release-please (0 errores).

El secreto `RELEASE_PLEASE_TOKEN` está creado: sin él, el workflow usaría `GITHUB_TOKEN`, que en
esta organización no puede crear PRs y cuyos PRs no disparan el check obligatorio de commitlint.

## 2. Configuración en GitHub

### 2.1 Tablero Kanban (GitHub Project)

- **Proyecto:** [ATED-Perú · Kanban](https://github.com/orgs/ResilientOps-Team/projects/1),
  enlazado al repositorio `Calidad_Software_B`.
- **Columnas (`Status`):** `Backlog → Listo → En curso → En revisión → Hecho`, según
  [03-organizacion-de-equipos.md](../03-organizacion-de-equipos.md#gestión-del-trabajo).

  | Columna | Significado |
  |---------|-------------|
  | Backlog | Tarea identificada, sin refinar o con dependencias pendientes |
  | Listo | Refinada, dependencias resueltas, lista para tomarse |
  | En curso | Asignada y en desarrollo (máximo 2 por persona) |
  | En revisión | PR abierto esperando al CODEOWNER y la CI en verde |
  | Hecho | PR fusionado y cumple la Definition of Done |

- **Campos extra:** `Grupo` (G1 … G5) y `Módulo` (M1 … M8) para filtrar vistas por equipo.
- **Acceso:** los equipos `g1-plataforma` … `g5-tablero` tienen permiso de escritura.

### 2.2 Etiquetas

| Familia | Etiquetas |
|---------|-----------|
| Grupo | `grupo:g1` … `grupo:g5` |
| Módulo | `modulo:1` … `modulo:8` |
| Tipo | `tipo:feat`, `tipo:test`, `tipo:ci`, `tipo:docs`, `tipo:refactor`, `tipo:deuda`, `tipo:tarea` |
| Sustentación | `sustentacion` (tareas ⭐ que se muestran en la demo) |

### 2.3 Milestones

Uno por módulo del curso, con su hito y versión:

| Milestone | Hito al cierre | Versión |
|-----------|----------------|:-------:|
| M1 · Fundamentos de calidad | Criterios de calidad, costos y registro de deuda técnica | `v0.1.0` |
| M2 · Git/GitHub y flujo colaborativo | Repositorio gobernado: protección, CODEOWNERS, plantillas, contratos OpenAPI | `v0.2.0` |
| M3 · Pruebas unitarias y TDD | Dominio con TDD y cobertura ≥ 70 % (chasis ≥ 80 %) | `v0.3.0` |
| M4 · Integración, E2E y BDD | Servicios integrados, contratos verificados, BDD/E2E en verde | `v0.4.0` |
| M5 · CI/CD | Pipeline completo con quality gates y releases automáticos | `v0.5.0` |
| M6 · Análisis estático y refactorización | SonarCloud sin bloqueantes, mutation score | `v0.6.0` |
| M7 · Seguridad, performance y observabilidad | Dependencias, carga, sanitizers, SLOs en Grafana | `v0.7.0` |
| M8 · Procesos, DevOps y postmortems | DoD aplicada, simulación de incidente y postmortem | `v1.0.0` |

### 2.4 Issues del backlog

- Cada fila de [05-tareas](../05-tareas/README.md) es un issue con su ID en el título
  (`[PLT-01] Branch protection en main`), descripción, criterio de aceptación, dependencias
  enlazadas como `#NN` y enlace a la fila del backlog.
- **122 issues** en total: 115 creados por G1 (#12 … #126) y 7 que G3 ya había abierto
  (MOT-02 … MOT-08, #2 … #8), a los que solo se les asignó su milestone.
- El `tipo:` de cada issue se dedujo del texto de la tarea; cada grupo puede corregirlo.
- Estado inicial: tareas de M1–M2 sin dependencias (o ya asignadas) en **Listo**, el resto en
  **Backlog**.

### 2.5 Equipos de la organización

Creados con los nombres exactos que usa `CODEOWNERS`, todos con permiso `write` sobre el
repositorio:

| Equipo | Grupo |
|--------|-------|
| `@ResilientOps-Team/g1-plataforma` | G1 · Plataforma y DevOps |
| `@ResilientOps-Team/g2-padron` | G2 · Padrón Único (Java) |
| `@ResilientOps-Team/g3-motor` | G3 · Motor de Coincidencias (C++) |
| `@ResilientOps-Team/g4-eventos` | G4 · Eventos y Notificaciones (Python) |
| `@ResilientOps-Team/g5-tablero` | G5 · Tablero de Control (Flutter) |

Integrantes de cada equipo (2026-12-07):

| Equipo | Integrantes |
|--------|-------------|
| `g1-plataforma` | AndreSanchezVega, JOSE352486, LuisServa2002 |
| `g2-padron` | McBikan, Ebertlimache |
| `g3-motor` | akobo05, Ox-Chema-xO |
| `g4-eventos` | Alkerg, shifu222, aclj20 |
| `g5-tablero` | frankhz28, EdySerrano, GermainR24 |

Criterio de aceptación de PLT-05 comprobado: en el PR #238, que tocó
`services/motor-coincidencias/`, GitHub pidió revisión a `g3-motor` automáticamente.

### 2.6 Protección de `main` (PLT-01)

Configurada sobre `main` con branch protection:

| Regla | Valor |
|-------|-------|
| PR obligatorio para entrar a `main` | Sí |
| Aprobaciones requeridas | 1 |
| Revisión obligatoria del CODEOWNER | No (desde 2026-12-04, por tiempos: basta 1 aprobación de cualquier miembro; CODEOWNERS sigue pidiendo revisión al equipo dueño) |
| Descartar aprobaciones al subir commits nuevos | Sí |
| Checks obligatorios | `Validar mensajes de commit`, `Quality gates · Resultado`, `Motor · Resultado`, `Eventos · Resultado` y `Notificaciones · Resultado` (desde 2026-12-06, PLT-19) |
| Rama actualizada con `main` antes del merge | Sí |
| Conversaciones resueltas antes del merge | Sí |
| Aplica también a administradores | Sí |
| Force-push y borrado de `main` | Bloqueados |

Cuando un grupo cree el workflow propio de su servicio, con un job `<Componente> · Resultado`,
ese check se agrega a la lista de obligatorios. **No se debe renombrar ni borrar un job
`· Resultado` obligatorio:** GitHub seguiría esperando ese check y todos los PRs quedarían
bloqueados hasta que un admin actualice la lista.

### 2.7 CI reutilizable por stack (PLT-18)

Rama `ci/plataforma-workflows-reutilizables`. Guía de uso para los grupos en
[chassis/build-logic/ci/README.md](../../../chassis/build-logic/ci/README.md).

| Archivo | Qué hace |
|---------|----------|
| `.github/workflows/reutilizable-java.yml` | `mvn verify` (Temurin 21) y umbral de cobertura sobre `jacoco.csv` |
| `.github/workflows/reutilizable-cpp.yml` | CMake + CTest con matriz GCC/Clang, cobertura con gcovr y job opcional de ASan + UBSan |
| `.github/workflows/reutilizable-python.yml` | `ruff check`, pytest y `--cov-fail-under` |
| `.github/workflows/reutilizable-flutter.yml` | `dart format`, `flutter analyze`, `flutter test --coverage` y umbral sobre `lcov.info` |
| `.github/workflows/ci-plataforma.yml` | Autoprueba: C++ contra el motor real; Java, Python y Flutter contra `chassis/build-logic/ci/ejemplos/` |

Decisiones:

- Los workflows viven en `.github/workflows/` porque GitHub no admite `workflow_call` en otra
  carpeta; `chassis/build-logic/ci/` guarda la documentación y los ejemplos.
- Todos aplican el umbral de cobertura con el mismo parámetro `coverage-min` (70 % por defecto),
  base de los quality gates de PLT-19.
- Los valores de los parámetros pasan a los scripts por variables de entorno, no interpolados
  en el `run`, para evitar inyección de comandos.
- El CI de cada servicio lo crea su grupo (PAD-17, MOT-12, EVT-12, APP-13) con el ejemplo del
  README: cada llamada ocupa entre 15 y 16 líneas de YAML (criterio: < 20).

### 2.8 Prueba de conformidad del chasis (PLT-11 ⭐)

Rama `feat/chasis-prueba-conformidad`. Herramienta en `chassis/tests/` (guía en su
[README](../../../chassis/tests/README.md)):

- `python -m conformidad http://servicio:puerto [--logs archivo|-]` devuelve 0 (conforme) o 1.
- Verifica `/health`, `/ready`, `/metrics`, errores RFC 9457, `traceparent` generado y
  reutilizado y, de forma opcional, el formato JSON de los logs, según los `ESTANDAR.md` de PLT-08.
- Escrita con TDD: 4 ciclos `test` (rojo) → `feat` (verde) y un `refactor` final; 48 pruebas,
  99 % de cobertura (mínimo exigido: 80 %).
- Solo biblioteca estándar de Python; las pruebas levantan un servicio conforme y otro que no.
- CI con el workflow reutilizable de Python; desde PLT-19 es el gate `Herramienta de conformidad`
  de `quality-gates.yml`.
- Supuesto documentado: una ruta inexistente responde 404 con Problem Details.

### 2.9 Quality gates (PLT-19)

Fusionado en el PR #234. Guía en
[chassis/build-logic/ci/README.md § Quality gates](../../../chassis/build-logic/ci/README.md#quality-gates).

| Archivo | Qué hace |
|---------|----------|
| `.github/workflows/quality-gates.yml` | Build, pruebas, cobertura y lint de cada componente, más la conformidad del chasis contra la imagen de cada servicio; el job `Quality gates · Resultado` los resume |
| `chassis/build-logic/ci/detectar-cambios.sh` | Decide qué gates corren según los archivos del PR |
| `chassis/build-logic/ci/conformidad-servicios.json` | Servicios a los que se aplica la conformidad, con su puerto y si bloquean |

Decisiones:

- Sin filtro `paths`: un workflow saltado deja su check obligatorio en *Pending* para siempre.
  Igual que `ci-motor.yml`, un job resumen siempre se ejecuta y es el único check obligatorio.
- `ci-chasis-python.yml` y `ci-conformidad.yml` pasan a ser gates de `quality-gates.yml`.
- El motor y G4 ya tienen workflows propios con su job resumen (`ci-motor.yml`, `ci-eventos.yml`,
  `ci-notificaciones.yml`); `quality-gates.yml` no los duplica y solo les aplica la conformidad.
- La conformidad arranca en **modo informe** para `eventos-trazabilidad` y `notificaciones`: les
  faltan los errores RFC 9457 en rutas inexistentes y los logs en JSON hasta que adopten la
  librería del chasis (EVT-05).
- Se corrigió un error de la herramienta de conformidad en consolas Windows (cp1252).

Checks obligatorios en `main` desde 2026-12-06: `Validar mensajes de commit`,
`Quality gates · Resultado`, `Motor · Resultado`, `Eventos · Resultado` y
`Notificaciones · Resultado`. Los jobs de conformidad en modo informe no son obligatorios.

En el PR #234 el gate de `app-tablero` falló sin un defecto del código: el canal estable de
Flutter marcó `material.dart` como deprecado y `flutter analyze` termina con código 1 aun con
avisos `info`. El reutilizable de Flutter usa ahora `--no-fatal-infos`.

### 2.10 SonarCloud (PLT-23)

Fusionado en el PR #238. Organización `resilientops-team` con un proyecto por servicio; guía en
[chassis/build-logic/ci/sonarcloud.md](../../../chassis/build-logic/ci/sonarcloud.md).

| Archivo | Qué hace |
|---------|----------|
| `services/<servicio>/sonar-project.properties` | Clave del proyecto, carpetas de código y pruebas y reporte de cobertura |
| `.github/workflows/sonarcloud.yml` | Genera la cobertura, analiza los servicios que cambiaron y espera el quality gate; el job `SonarCloud · Resultado` los resume |

Decisiones:

- Un solo token de SonarCloud (secreto `SONAR_TOKEN`) para los cinco proyectos.
- Quality gate *Sonar way* sobre el código nuevo. `SonarCloud · Resultado` todavía no es
  obligatorio en `main`.
- Sin `SONAR_TOKEN` (PR de Dependabot o de forks) los análisis se saltan en lugar de fallar.
- El análisis C++ del motor recibe `compile_commands.json` con ruta absoluta: el sensor la
  resuelve desde la raíz del repositorio.

Después del merge, cada push a `main` falló con *Organization is not allowed to access data from
non main branches*: SonarCloud llamó `master` a la rama principal de los proyectos creados a mano.
Se renombró a `main` en los cinco proyectos y se documentó en la guía. El primer análisis
posterior no tenía base de código nuevo (quality gate `NONE`); desde el segundo, los cinco pasan.

Primer análisis completo de `main` (2026-12-07):

| Servicio | Cobertura | Bugs | Vulnerabilidades | Code smells |
|----------|-----------|------|------------------|-------------|
| `motor-coincidencias` | 86.4 % | 0 | 0 | 5 (`memory_order` explícito en `src/api/admision.cpp`) |
| `eventos-trazabilidad` | 99.0 % | 0 | 0 | 0 |
| `notificaciones` | 92.5 % | 0 | 1 (conexión sin contraseña en desarrollo, `config.py`) | 0 |
| `app-tablero` | 97.6 % | 0 | 0 | 0 |
| `padron-ciudadano` | 96.2 % | 0 | 0 | 0 |

Los hallazgos son de código anterior al análisis y quedan para G3 (motor) y G4 (notificaciones).

## 3. Pendientes inmediatos de G1

- [x] PLT-05 (#16): integrantes en todos los equipos; `CODEOWNERS` pide revisión al grupo dueño.
- [x] PLT-18: revisión y merge de los workflows reutilizables (#29).
- [x] PLT-08: `ESTANDAR.md` del chasis (#19).
- [x] PLT-09: ADR 0001–0007 (#20).
- [x] PLT-13: revisión y merge de `deploy/docker-compose.yml` (#24); base del hito de la semana 6.
- [x] PLT-20: imágenes base y publicación en GHCR (#31).
- [x] PLT-14, PLT-15, PLT-16, PLT-25 y PLT-26 fusionados (PR #159 … #163).
- [x] PLT-22 y PLT-27 fusionados (PR #180 y #181).
- [ ] PLT-24 (#35): revisión y merge de Trivy + SBOM (PR #177); activar alertas de Dependabot y
  secret scanning en los ajustes del repositorio.
- [x] PLT-19 (#30): quality gates fusionados (PR #234) y configurados como checks obligatorios.
- [x] PLT-28 (#39): runbook y simulación de incidente (PR #256).
- [x] PLT-29 (#40): plantilla y primer postmortem sin culpa (PR #268).
- [x] PLT-23 (#34): SonarCloud con un proyecto por servicio (PR #238), en verde en `main`.

**Hito de la semana 2 cumplido:** esqueletos de los 5 componentes creados y `main` protegida.

## 4. Registro de cambios

| Fecha | Cambio |
|-------|--------|
| 2026-11-30 | Rama de gobierno del repositorio publicada (PLT-02 … PLT-06) |
| 2026-11-30 | Tablero Kanban, campos, etiquetas, milestones y 115 issues del backlog |
| 2026-11-30 | Equipos `g1` … `g5` creados con acceso de escritura al repositorio y al tablero |
| 2026-11-30 | PR #127 abierto; `main` protegida (PR, 1 aprobación, CODEOWNER, commitlint) |
| 2026-11-30 | PLT-21: release-please por servicio en la rama `ci/plataforma-release-please` |
| 2026-12-04 | PLT-07: `service-a` → `padron-ciudadano`, esqueleto de `app-tablero` y carpetas de la estructura objetivo en la rama `chore/plataforma-estructura-servicios` |
| 2026-12-04 | Protección de `main`: la revisión del CODEOWNER deja de ser obligatoria (1 aprobación de cualquier miembro) |
| 2026-12-04 | PLT-18: workflows reutilizables para Java, C++, Python y Flutter con autoprueba |
| 2026-12-05 | PLT-11: prueba de conformidad del chasis con TDD (`python -m conformidad`) |
| 2026-12-04 | PLT-13: `deploy/docker-compose.yml` con CockroachDB 3 nodos + HAProxy, RabbitMQ, Mailpit, Traefik y los 5 componentes por perfil, en la rama `feat/deploy-compose-sistema` |
| 2026-12-04 | PLT-13 fusionado (PR #141) |
| 2026-12-04 | PLT-20: plantillas Dockerfile por stack, workflow reutilizable de imágenes con publicación en GHCR y autoprueba, en la rama `ci/plataforma-imagenes-docker` |
| 2026-12-05 | PLT-20 fusionado (PR #157): plantillas Dockerfile por stack y publicación en GHCR |
| 2026-12-05 | PLT-14 fusionado (PR #159): bases, usuarios y replicación 3; `SELECT` e `INSERT` siguen funcionando con `nodo-centro` caído |
| 2026-12-05 | PLT-15 fusionado (PR #160): rutas `/api/v1/*`, validación de JWT y emisor de tokens de desarrollo |
| 2026-12-05 | PLT-26 fusionado (PR #161): Prometheus + Grafana con tableros por servicio, SLOs y burn rate |
| 2026-12-05 | PLT-16 fusionado (PR #162): arnés E2E con Behave y escenarios CU-01 → CU-06 |
| 2026-12-05 | PLT-25 fusionado (PR #163): k6 sobre el gateway; p95 < 20 ms a 20 peticiones/s |
| 2026-12-06 | PLT-09, PLT-12 y PLT-17 fusionados (PR #173, #174, #175) y ajustes de estándares (PR #172) |
| 2026-12-06 | PLT-22: job E2E nocturno en la rama `ci/plataforma-e2e-nocturno` |
| 2026-12-06 | PLT-27: Loki + Promtail y búsqueda por `trace_id` en la rama `feat/deploy-logs-trazas` |
| 2026-12-06 | PLT-22 y PLT-27 fusionados (PR #180 y #181); Dependabot de PLT-24 fusionado (PR #176) |
| 2026-12-06 | PLT-19: quality gates con un único check obligatorio en la rama `ci/plataforma-quality-gates` |
| 2026-12-06 | PLT-19 fusionado (PR #234); `main` exige 5 checks: commitlint, Quality gates, Motor, Eventos y Notificaciones |
| 2026-12-07 | PLT-23 fusionado (PR #238); rama principal renombrada a `main` en SonarCloud y los 5 servicios en verde |
| 2026-12-07 | PLT-28 y PLT-29 fusionados (PR #256 y #268): runbook, simulación de la caída de `nodo-centro` y primer postmortem |
| 2026-12-07 | PLT-05 cerrada: Ebertlimache agregado a `g2-padron`; todos los equipos tienen integrantes |
