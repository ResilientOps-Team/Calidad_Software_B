# Workflows reutilizables de CI (PLT-18)

Un workflow por stack que hace **build, lint, pruebas y umbral de cobertura**. Cada servicio lo
llama desde su propio workflow con menos de 20 líneas de YAML, así todos los grupos usan el
mismo pipeline y los quality gates (PLT-19) se aplican igual en los cuatro stacks.

GitHub exige que los workflows reutilizables vivan en `.github/workflows/`, por eso están allí
y no en esta carpeta. Aquí queda la documentación y los proyectos de ejemplo con los que se
autoprueban.

| Stack | Workflow | Qué hace |
|-------|----------|----------|
| Java (Maven) | [`reutilizable-java.yml`](../../../.github/workflows/reutilizable-java.yml) | `mvn verify` con Temurin y umbral de cobertura de JaCoCo |
| C++ (CMake) | [`reutilizable-cpp.yml`](../../../.github/workflows/reutilizable-cpp.yml) | Build y CTest con **GCC y Clang**, cobertura con gcovr y job opcional de ASan + UBSan |
| Python | [`reutilizable-python.yml`](../../../.github/workflows/reutilizable-python.yml) | `ruff check`, pytest y umbral de cobertura con pytest-cov |
| Flutter | [`reutilizable-flutter.yml`](../../../.github/workflows/reutilizable-flutter.yml) | `dart format`, `flutter analyze` (falla con `warning` o `error`; los `info` solo se informan), `flutter test --coverage` y umbral sobre `lcov.info` |

Todos publican sus reportes como artefactos y escriben la cobertura en el resumen del job.

## Cómo usarlo en un servicio

Crea `.github/workflows/ci-<servicio>.yml`. El filtro `paths` hace que solo corra cuando cambia
tu servicio. Copia el ejemplo de tu stack:

### Java · padrón (PAD-17)

```yaml
name: CI · padron-ciudadano
on:
  pull_request:
    paths: [services/padron-ciudadano/**, .github/workflows/ci-padron-ciudadano.yml]
  push:
    branches: [main]
    paths: [services/padron-ciudadano/**]
permissions:
  contents: read
jobs:
  ci:
    uses: ./.github/workflows/reutilizable-java.yml
    with:
      working-directory: services/padron-ciudadano
      coverage-min: 70
```

Requisito: el `pom.xml` debe incluir `jacoco-maven-plugin` con `prepare-agent` y `report` en
la fase `verify` (ver [ejemplos/java/pom.xml](ejemplos/java/pom.xml)).

### C++ · motor (MOT-12)

```yaml
name: CI · motor-coincidencias
on:
  pull_request:
    paths: [services/motor-coincidencias/**, .github/workflows/ci-motor-coincidencias.yml]
  push:
    branches: [main]
    paths: [services/motor-coincidencias/**]
permissions:
  contents: read
jobs:
  ci:
    uses: ./.github/workflows/reutilizable-cpp.yml
    with:
      working-directory: services/motor-coincidencias
      coverage-min: 70
      sanitizers-option: MOTOR_SANITIZERS
```

### Python · eventos y notificaciones (EVT-12)

```yaml
name: CI · eventos-trazabilidad
on:
  pull_request:
    paths: [services/eventos-trazabilidad/**, .github/workflows/ci-eventos-trazabilidad.yml]
  push:
    branches: [main]
    paths: [services/eventos-trazabilidad/**]
permissions:
  contents: read
jobs:
  ci:
    uses: ./.github/workflows/reutilizable-python.yml
    with:
      working-directory: services/eventos-trazabilidad
      coverage-min: 70
```

Requisito: `pyproject.toml` con un extra `dev` (`pip install -e ".[dev]"`); si se instala de
otra forma, pasa `install-command`. Para `notificaciones` se repite con su carpeta.

### Flutter · app-tablero (APP-13)

La app tiene su propio workflow, [`ci-app-tablero.yml`](../../../.github/workflows/ci-app-tablero.yml).
No usa filtro `paths`: igual que motor, eventos y notificaciones, un job `cambios` decide si corre y
el job `App tablero · Resultado` resume a los demás. La llamada al reutilizable es:

```yaml
  flutter:
    name: Flutter
    needs: cambios
    if: ${{ needs.cambios.outputs.app == 'true' }}
    uses: ./.github/workflows/reutilizable-flutter.yml
    with:
      working-directory: services/app-tablero
      coverage-min: 70
```

## Parámetros

| Parámetro | Stacks | Por defecto | Para qué |
|-----------|--------|-------------|----------|
| `working-directory` | todos | (obligatorio) | Carpeta del servicio |
| `coverage-min` | todos | `70` | Cobertura mínima de líneas en %; `0` desactiva el umbral |
| `java-version` | Java | `21` | Versión de Temurin |
| `maven-args` | Java | — | Argumentos extra para `mvn verify` |
| `cmake-args` | C++ | — | Argumentos extra al configurar CMake |
| `coverage-filter` | C++ | `src/` | Fuentes que cuentan para la cobertura (regex de gcovr) |
| `sanitizers-option` | C++ | — | Opción de CMake que activa ASan/UBSan; si se omite, no hay job de sanitizers |
| `python-version` | Python | `3.12` | Versión de Python |
| `source-dir` | Python | `src` | Paquete o carpeta cuya cobertura se mide |
| `install-command` | Python | `pip install -e ".[dev]"` | Cómo se instalan el servicio y sus dependencias |
| `artifact-name` | Python | `reportes-python` | Nombre del artefacto de reportes; debe ser único si el workflow se llama varias veces en una misma ejecución |
| `flutter-version` | Flutter | última estable | Versión de Flutter |

**Umbrales del plan:** cobertura ≥ 70 % en los servicios y ≥ 80 % en el chasis desde el módulo 3
([04-plan-por-modulos.md](../../../docs/proyecto/04-plan-por-modulos.md)).

## Quality gates

[`quality-gates.yml`](../../../.github/workflows/quality-gates.yml) (PLT-19) aplica los gates a
cada componente en todos los PR a `main`:

| Gate | Componente | Qué exige |
|------|------------|-----------|
| Build, pruebas, cobertura y lint | `padron-ciudadano` (cuando tenga `pom.xml`) | `mvn verify` y JaCoCo ≥ 70 % |
| | Librería del chasis Python y herramienta de conformidad | Lo mismo con cobertura ≥ 80 % |
| | Librería del chasis C++ (`chassis/libs/cpp`) | GCC y Clang, pruebas con la conformidad contra su servidor de ejemplo, cobertura ≥ 80 %, ASan+UBSan y ThreadSanitizer |
| Conformidad del chasis | Servicios de [`conformidad-servicios.json`](conformidad-servicios.json) | Construye su `Dockerfile`, levanta la imagen y corre `python -m conformidad` con los logs del contenedor |

Cuatro componentes tienen sus propios gates, que van más allá del mínimo:

| Workflow | Check resumen | Gates |
|----------|---------------|-------|
| [`ci-motor.yml`](../../../.github/workflows/ci-motor.yml) | `Motor · Resultado` | GCC/Clang, cobertura, sanitizers, Valgrind, ejemplos del contrato y Spectral |
| [`ci-eventos.yml`](../../../.github/workflows/ci-eventos.yml) | `Eventos · Resultado` | ruff, pytest y cobertura ≥ 70 %, Behave, pylint, mypy y pip-audit |
| [`ci-notificaciones.yml`](../../../.github/workflows/ci-notificaciones.yml) | `Notificaciones · Resultado` | ruff, pytest y cobertura ≥ 70 %, pylint, mypy y pip-audit |
| [`ci-app-tablero.yml`](../../../.github/workflows/ci-app-tablero.yml) | `App tablero · Resultado` | `dart format`, `flutter analyze`, `flutter test`, cobertura ≥ 70 % y build web en release |

La conformidad del chasis de eventos y notificaciones sí corre en `quality-gates.yml`.

**Checks obligatorios en `main`:** `Validar mensajes de commit`, `Quality gates · Resultado`,
`Motor · Resultado`, `Eventos · Resultado` y `Notificaciones · Resultado`. Cada uno es un job que siempre se ejecuta y resume a los demás, así que un
PR que no toca un componente no espera checks que nunca van a llegar.

**Qué gates corren:** [`detectar-cambios.sh`](detectar-cambios.sh) compara el PR con su base y
activa solo los componentes que cambiaron y ya tienen proyecto. Si cambia un workflow
reutilizable, corren todos los componentes que lo usan; si cambia `quality-gates.yml` o el
script, corren todos. Para probarlo sin GitHub:

```bash
ARCHIVOS_CAMBIADOS="services/notificaciones/src/main.py" bash chassis/build-logic/ci/detectar-cambios.sh
```

### Conformidad: de informe a bloqueante

Cada servicio de `conformidad-servicios.json` tiene su puerto (`ATED_PORT`) y `bloquea`:

```json
{ "servicio": "notificaciones", "puerto": 8084, "bloquea": false }
```

- `bloquea: false` (modo informe): el job de conformidad se ve en rojo y deja el detalle en el
  resumen de la ejecución, pero no bloquea el PR.
- `bloquea: true`: un fallo de conformidad bloquea el PR.

Al 7 de diciembre, `eventos-trazabilidad` y `notificaciones` pasan `/health`, `/ready`,
`/metrics` y `traceparent`, pero una ruta inexistente responde `application/json` en lugar de
Problem Details (RFC 9457) y los logs de uvicorn no son JSON; los resuelven al adoptar la librería
del chasis (EVT-05). Cuando un servicio pase la prueba, su grupo cambia `bloquea` a
`true` en un PR. Un servicio nuevo con `Dockerfile` se agrega a la lista con `bloquea: false`.

### Agregar un componente

1. Agrega su salida y la llamada `gate` en `detectar-cambios.sh`.
2. Agrega su job en `quality-gates.yml` con el workflow reutilizable de su stack y súmalo a los
   `needs` de `resultado`.
3. Si el componente necesita jobs propios (como el motor o G4), créalos en el workflow de su
   servicio con un job `<Componente> · Resultado`, quita su gate de `quality-gates.yml` y pide a
   G1 que agregue el check a los obligatorios.

## Autoprueba

[`ci-plataforma.yml`](../../../.github/workflows/ci-plataforma.yml) ejecuta los cuatro workflows
cada vez que cambian: C++ contra el motor real y Java, Python y Flutter contra los proyectos
mínimos de [`ejemplos/`](ejemplos/). Si modificas un workflow reutilizable, ese job debe quedar
en verde antes del merge.

Contratos entre servicios: ver [pacts.md](pacts.md) (PLT-17).

Análisis estático en SonarCloud: ver [sonarcloud.md](sonarcloud.md) (PLT-23).
