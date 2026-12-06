# 3. Organización de equipos

## 3.1 Grupos

Un grupo por stack del temario más un grupo de plataforma que integra a todos.

| Grupo | Nombre | Stack | Dueño de | Lidera en el curso |
|-------|--------|-------|----------|--------------------|
| **G1** | Plataforma y DevOps | YAML, Docker, Bash/Python | `.github/`, `chassis/build-logic`, `chassis/cross-cutting` (estándares), `chassis/tests`, `deploy/`, `e2e/` (arnés) | Módulos 1, 2, 5 y 8; observabilidad del módulo 7 |
| **G2** | Padrón Único | Java / Spring Boot | `services/padron-ciudadano`, `chassis/libs/java` | Contract testing (consumidor del motor), Checkstyle/PMD/SpotBugs |
| **G3** | Motor de Coincidencias | C++ | `services/motor-coincidencias`, `chassis/libs/cpp` | Sanitizers (ASan/UBSan) y Valgrind, clang-tidy/cppcheck |
| **G4** | Eventos y Notificaciones | Python | `services/eventos-trazabilidad`, `services/notificaciones`, `chassis/libs/python`, `data/` | Datos sintéticos, pruebas de carga, pylint/mypy |
| **G5** | Tablero de Control | Flutter / Dart | `services/app-tablero`, `chassis/libs/dart` | E2E de interfaz con `integration_test`, `dart analyze` |

### Si el número de grupos es distinto

- **4 grupos:** G1 se reparte: cada grupo de stack mantiene su propio workflow de CI y G4 asume
  `deploy/` y la observabilidad.
- **6 grupos:** `notificaciones` pasa a un G6 (Python) y G4 se queda solo con
  `eventos-trazabilidad` y `data/`.

## 3.2 Roles transversales

Cada grupo nombra a una persona para cada rol. Los roles rotan cada módulo para que todos pasen
por ellos (y para que la evaluación individual tenga evidencia).

| Rol | Uno por grupo | Qué hace |
|-----|---------------|----------|
| Representante de calidad | Sí | Asiste al **comité de calidad** (15 min, 1 vez por semana): revisa indicadores, deuda técnica y bloqueos entre grupos |
| Revisor cruzado | Sí | Revisa al menos 1 PR por semana de **otro** grupo |
| Responsable de release | Rotativo entre grupos | Coordina el tag semántico y las notas de versión del módulo |
| Integrador | G1 | Mantiene `main` en verde y el `docker-compose` levantando |

## 3.3 Reglas de colaboración

### Ramas y commits

- Estrategia: **GitHub Flow** sobre `main` protegida; ramas cortas (< 3 días) en lo posible,
  acercándose a *trunk-based*.
- Nombres de rama en español con el tipo de Conventional Commits:
  `feat/padron-importacion-csv`, `fix/motor-jaro-winkler-vacios`, `docs/adr-base-distribuida`.
- Commits en español con tipo en inglés y ámbito = componente:
  `feat(padron): agrega importación de CSV de MINAGRI`,
  `test(motor): agrega casos de apellidos compuestos`,
  `ci(plataforma): agrega workflow de C++`.
- Ámbitos válidos: `chasis`, `padron`, `motor`, `eventos`, `notificaciones`, `tablero`, `e2e`,
  `deploy`, `docs`, `ci`, `plataforma`.

### Pull Requests

- Todo cambio entra por PR; nadie hace push directo a `main`.
- Mínimo **1 aprobación** de cualquier miembro y **CI en verde** (quality gate). `CODEOWNERS`
  pide revisión al equipo dueño del área; su aprobación es recomendable pero no obligatoria
  (regla ajustada el 2026-12-04 para no bloquear PRs que tocan carpetas de varios grupos).
- PRs que tocan `chassis/` o `deploy/`: se recomienda además la revisión de **otro grupo**.
- PRs pequeños (idealmente < 400 líneas cambiadas) y enlazados a su issue (`Closes #NN`).
- Conflictos: los resuelve el autor del PR rebasando sobre `main`; si involucra a otro grupo, se
  resuelve en pareja.

### CODEOWNERS propuesto

Reemplazar `@ResilientOps-Team/gX` por los equipos o usuarios reales de GitHub.

```
# Por defecto: plataforma
*                                   @ResilientOps-Team/g1-plataforma

/chassis/libs/java/                 @ResilientOps-Team/g2-padron
/chassis/libs/cpp/                  @ResilientOps-Team/g3-motor
/chassis/libs/python/               @ResilientOps-Team/g4-eventos
/chassis/libs/dart/                 @ResilientOps-Team/g5-tablero

/services/padron-ciudadano/         @ResilientOps-Team/g2-padron
/services/motor-coincidencias/      @ResilientOps-Team/g3-motor
/services/eventos-trazabilidad/     @ResilientOps-Team/g4-eventos
/services/notificaciones/           @ResilientOps-Team/g4-eventos
/services/app-tablero/              @ResilientOps-Team/g5-tablero
/data/                              @ResilientOps-Team/g4-eventos

# Los estándares los aprueba plataforma + al menos un grupo de stack
/chassis/cross-cutting/             @ResilientOps-Team/g1-plataforma @ResilientOps-Team/g2-padron @ResilientOps-Team/g3-motor @ResilientOps-Team/g4-eventos @ResilientOps-Team/g5-tablero
```

### Gestión del trabajo

- Un **GitHub Project** (tablero Kanban) compartido: `Backlog → Listo → En curso → En revisión → Hecho`.
- Cada tarea de [05-tareas](05-tareas/README.md) se convierte en un issue con su ID en el título
  (`[PAD-03] Importación de CSV`) y etiquetas `grupo:g2`, `modulo:3`, `tipo:feat`.
- Un **milestone por módulo** (M1 … M8) para medir el avance.

## 3.4 Dependencias entre grupos

```mermaid
flowchart LR
    G1[G1 Plataforma] -- estándares, CI, compose --> G2[G2 Padrón] & G3[G3 Motor] & G4[G4 Eventos] & G5[G5 Tablero]
    G3 -- API /normalizar /agrupar --> G2
    G2 -- API /productores --> G4
    G4 -- datos sintéticos --> G2
    G2 & G4 -- APIs vía gateway --> G5
```

Para no bloquearse: **cada proveedor publica primero su `openapi.yaml`** y los consumidores
trabajan contra un *mock* generado del contrato (WireMock en Java, `respx`/Prism en Python,
`mockito`/`http` mock en Dart) hasta que la implementación real esté lista.
