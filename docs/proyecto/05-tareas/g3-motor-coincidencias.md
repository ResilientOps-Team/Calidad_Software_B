# G3 · Motor de Coincidencias (C++)

**Misión:** "en un lugar tu apellido está bien escrito y en otro no; en uno el paterno y el
materno están separados y en otro juntos". El motor normaliza nombres y decide, con alto
rendimiento, si dos registros son la misma persona.

**Dueño de:** `services/motor-coincidencias`, `chassis/libs/cpp`.
**Stack:** C++20, CMake, CTest, GoogleTest, servidor HTTP ligero (cpp-httplib o Crow),
nlohmann/json, gcovr, clang-tidy, cppcheck, ASan/UBSan, Valgrind, Mull, Google Benchmark.

## Reglas de negocio (propuesta)

- Normalización: mayúsculas, sin tildes (`Ñ` se conserva), espacios colapsados, partículas
  unificadas (`DE LA`, `DEL`, `DE LOS`), separación de apellidos compuestos.
- Similitud: Jaro-Winkler sobre nombre completo normalizado, con Levenshtein como desempate.
- Agrupación por lote: *blocking* por iniciales + año de nacimiento para no comparar todos contra
  todos (O(n²)) — el punto del video sobre volumen.
- Sin estado: puede escalarse a N réplicas sin coordinación.

## Tareas

| ID | Mód. | Tarea | Criterio de aceptación | Depende de |
|----|:----:|-------|------------------------|------------|
| MOT-01 | 1 | Requisitos de calidad del motor | Umbrales: cobertura ≥ 70 %, 0 errores de sanitizers, ≥ 50 000 comparaciones/s | — |
| MOT-02 | 2 | Esqueleto CMake con `src/{api,application,domain}`, GoogleTest vía FetchContent | `cmake --build` + `ctest` en local | PLT-07 |
| MOT-03 | 2 | `openapi.yaml` v1 del motor | Aprobado por G2 | — |
| MOT-04 ⭐ | 3 | Kata TDD: Jaro-Winkler y normalización de nombres | Historial rojo → verde → refactor; casos con tildes, Ñ, vacíos | — |
| MOT-05 | 3 | `chassis/libs/cpp`: health, `/metrics` en texto Prometheus, logs JSON, `traceparent`, errores RFC 9457 | Pasa la prueba de conformidad PLT-11 | PLT-08 |
| MOT-06 | 3 | Dominio con TDD: `normalizar`, `comparar`, `agrupar` (con *blocking*) | Pruebas unitarias; `agrupar` de 10 000 registros < 2 s | MOT-04 |
| MOT-07 | 3 | Cobertura con gcovr | ≥ 70 % en el servicio, ≥ 80 % en `libs/cpp` | MOT-06 |
| MOT-08 | 4 | Endpoints `POST /normalizar`, `POST /comparar`, `POST /agrupar` | Respuestas conforme al contrato | MOT-06 |
| MOT-09 | 4 | Verificación del Pact como **proveedor** (consumidor: padrón) con el verificador standalone | Pact de G2 verificado en CI | PLT-17, PAD-14 |
| MOT-10 | 4 | BDD con fixtures + CTest: escenarios Gherkin traducidos a casos (`Dado`/`Cuando`/`Entonces`) | `.feature` + pruebas en verde | MOT-08 |
| MOT-11 | 4 | Dockerfile multi-etapa (compilación → imagen mínima, usuario no root) | Imagen < 50 MB | PLT-20 |
| MOT-12 | 5 | Workflow de CI con CMake/CTest usando el workflow reutilizable (matriz GCC y Clang) | Required check en los PRs del motor | PLT-18 |
| MOT-13 | 6 | clang-tidy y cppcheck en CI | 0 advertencias de las categorías `bugprone-*`, `cert-*` | — |
| MOT-14 | 6 | Refactorizar los 3 peores *code smells* / funciones con complejidad > 10 | PR `refactor(motor):` con métricas antes/después | PLT-23 |
| MOT-15 | 6 | Mutation testing con Mull | Mutation score ≥ 60 % en `domain` | MOT-06 |
| MOT-16 ⭐ | 7 | Jobs de ASan + UBSan y Valgrind (memcheck) en CI; documentar al menos un error real encontrado y corregido | 0 errores en `main` | MOT-12 |
| MOT-17 | 7 | Google Benchmark de `comparar` y `agrupar`; prueba de carga HTTP | Reporte de comparaciones/s y p95 | MOT-08 |
| MOT-18 | 7 | Fuzzing básico de `normalizar` (libFuzzer) — opcional | Sin crashes en 10 min | MOT-16 |
| MOT-19 | 7 | SLIs del motor exportados (latencia de `/agrupar`, tamaño de lote) | Visibles en Grafana | PLT-26 |
| MOT-20 | 8 | Participar en la simulación de incidente y en el postmortem | Acciones asignadas al grupo cerradas | PLT-28 |
