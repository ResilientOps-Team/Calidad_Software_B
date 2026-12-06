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
| Flutter | [`reutilizable-flutter.yml`](../../../.github/workflows/reutilizable-flutter.yml) | `dart format`, `flutter analyze`, `flutter test --coverage` y umbral sobre `lcov.info` |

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

```yaml
name: CI · app-tablero
on:
  pull_request:
    paths: [services/app-tablero/**, .github/workflows/ci-app-tablero.yml]
  push:
    branches: [main]
    paths: [services/app-tablero/**]
permissions:
  contents: read
jobs:
  ci:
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

## Autoprueba

[`ci-plataforma.yml`](../../../.github/workflows/ci-plataforma.yml) ejecuta los cuatro workflows
cada vez que cambian: C++ contra el motor real y Java, Python y Flutter contra los proyectos
mínimos de [`ejemplos/`](ejemplos/). Si modificas un workflow reutilizable, ese job debe quedar
en verde antes del merge.

Contratos entre servicios: ver [pacts.md](pacts.md) (PLT-17).