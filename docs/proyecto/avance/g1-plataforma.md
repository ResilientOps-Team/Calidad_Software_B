# Avance de G1 · Plataforma y DevOps

Bitácora de lo que G1 creó y configuró en el repositorio y en la organización
`ResilientOps-Team`. Sirve como evidencia de progreso para la sustentación y como guía para que
los demás grupos sepan qué ya está disponible. El backlog completo está en
[05-tareas/g1-plataforma.md](../05-tareas/g1-plataforma.md).

**Última actualización:** 2026-11-30

## Resumen

| Estado | Tareas | Issues |
|--------|--------|--------|
| En revisión (PR #127) | PLT-02, PLT-03, PLT-04, PLT-05, PLT-06 | #13, #14, #15, #16, #17 |
| Configurada, falta cerrar el issue | PLT-01 | #12 |
| En curso (rama `ci/plataforma-release-please`) | PLT-21 | #32 |
| En revisión (rama `chore/plataforma-estructura-servicios`) | PLT-07 | #18 |
| Listo para tomar | PLT-08, PLT-09 | #19, #20 |
| Backlog | PLT-10 … PLT-30 | #21 … #41 |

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

> **Pendiente:** cada grupo debe tener a sus integrantes dentro de su equipo; si no, el
> `CODEOWNERS` no puede pedirles revisión.

### 2.6 Protección de `main` (PLT-01)

Configurada sobre `main` con branch protection:

| Regla | Valor |
|-------|-------|
| PR obligatorio para entrar a `main` | Sí |
| Aprobaciones requeridas | 1 |
| Revisión obligatoria del CODEOWNER | Sí |
| Descartar aprobaciones al subir commits nuevos | Sí |
| Checks obligatorios | `Validar mensajes de commit` (commitlint) |
| Rama actualizada con `main` antes del merge | Sí |
| Conversaciones resueltas antes del merge | Sí |
| Aplica también a administradores | Sí |
| Force-push y borrado de `main` | Bloqueados |

Cuando existan los workflows de cada servicio (PLT-18/PLT-19), sus checks se agregan a la
lista de obligatorios.

## 3. Pendientes inmediatos de G1

- [ ] Agregar a los integrantes de cada grupo a su equipo de GitHub (cierra PLT-05).
- [x] Proteger `main` (PLT-01, #12).
- [ ] Revisión y merge del PR de `chore/plataforma-gobierno-repositorio` (cierra #13 … #17).
- [ ] PLT-21: abrir el PR de `ci/plataforma-release-please` cuando entre el #127 y crear el
      secreto `RELEASE_PLEASE_TOKEN` (token *fine-grained* con permisos *Contents* y
      *Pull requests* de lectura/escritura sobre este repositorio, o una GitHub App).
- [ ] PLT-07: renombrar `service-a` → `padron-ciudadano` y crear las carpetas de los 5
      componentes (#18). Desbloquea los esqueletos de G2, G4 y G5.
- [ ] PLT-08: `ESTANDAR.md` de cada aspecto del chasis (#19).
- [ ] PLT-09: ADR 0001–0007 (#20).

**Hito de la semana 2:** esqueletos de los 5 componentes creados y `main` protegida.

## 4. Registro de cambios

| Fecha | Cambio |
|-------|--------|
| 2026-11-30 | Rama de gobierno del repositorio publicada (PLT-02 … PLT-06) |
| 2026-11-30 | Tablero Kanban, campos, etiquetas, milestones y 115 issues del backlog |
| 2026-11-30 | Equipos `g1` … `g5` creados con acceso de escritura al repositorio y al tablero |
| 2026-11-30 | PR #127 abierto; `main` protegida (PR, 1 aprobación, CODEOWNER, commitlint) |
| 2026-11-30 | PLT-21: release-please por servicio en la rama `ci/plataforma-release-please` |
| 2026-12-04 | PLT-07: `service-a` → `padron-ciudadano`, esqueleto de `app-tablero` y carpetas de la estructura objetivo en la rama `chore/plataforma-estructura-servicios` |
