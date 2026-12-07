# Motor de Coincidencias

Servicio C++20 sin estado que normaliza nombres de personas y decide, con alto
rendimiento, si dos registros corresponden a la misma persona. Su consumidor es
`padron-ciudadano`, que le envía lotes de registros para deduplicar.

Responde al problema del video base del curso: "en un lugar tu apellido está
bien escrito y en otro no; en uno el paterno y el materno están separados y en
otro juntos".

## Estructura

```
motor-coincidencias/
├── src/
│   ├── domain/        # Normalización, similitud (Jaro-Winkler, Levenshtein),
│   │                  # blocking y agrupación. Sin dependencias de HTTP.
│   ├── application/   # Casos de uso que orquestan el dominio.
│   └── api/           # Servidor HTTP y serialización JSON.
├── tests/             # GoogleTest (via FetchContent) + CTest
├── api/               # openapi.yaml (contrato, MOT-03)
└── config/            # Configuración externalizada
```

## Requisitos

- CMake >= 3.22
- Compilador con soporte C++20 (GCC 12+ o Clang 15+)
- Conexión a internet en la primera configuración (FetchContent descarga GoogleTest y, a
  través de la librería del chasis `chassis/libs/cpp`, nlohmann/json y cpp-httplib)
- Python 3.12+ para la prueba de conformidad del chasis (opcional: sin él se omite)

## Compilar y correr las pruebas

```
cmake -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

Si el Python 3.12+ no es el `python3` del sistema, indícalo al configurar:
`cmake -B build -DPython3_EXECUTABLE=/ruta/a/python3.12`.

## Servidor HTTP

El ejecutable `motor` tiene instalado el chasis (`chassis/libs/cpp`): `/health`, `/ready`,
`/metrics`, `traceparent`, logs JSON en la salida estándar y errores RFC 9457, y atiende las
rutas del contrato (`api/openapi.yaml`): `POST /api/v1/normalizar`, `/comparar` y `/agrupar`.

```
./build/motor > logs.jsonl        # puerto 8082; ATED_PORT, ATED_NODO y ATED_SERVICE_NAME lo cambian
curl -s localhost:8082/health
```

Con SIGTERM o Ctrl+C, `/ready` pasa a 503, termina las peticiones en curso y sale con 0.

`./build/motor --salud` es el `HEALTHCHECK` de la imagen, que no tiene shell ni curl: pregunta a
`/health` en el puerto de `ATED_PORT` y sale con 0 si responde 200, o con 1 si no responde, da otro
estado o tarda más de 2 s. La prueba `motor_salud` de `ctest` (puerto 18084,
`-DMOTOR_PUERTO_SALUD=...`) lo comprueba con el binario real.

**Sobrecarga.** Solo `/agrupar` es caro (hasta segundos con 10 000 registros), así que se
admiten a lo sumo tantos `/agrupar` simultáneos como núcleos (`hardware_concurrency()`, al menos
1). El siguiente recibe **503** con `Retry-After: 1` (respuesta `Sobrecarga` del contrato) antes de
analizar el cuerpo; el cliente reintenta después de ese tiempo. Las demás rutas, incluidas
`/health` y `/metrics`, no se limitan. Sin esto, cuando la cola de cpp-httplib se llena, httplib
cierra el socket sin responder.

La prueba `conformidad` de `ctest` arranca el motor en el puerto 18082
(`-DMOTOR_PUERTO_CONFORMIDAD=...` lo cambia), le pasa la prueba de conformidad del chasis
(PLT-11) con sus logs y lo apaga con SIGTERM.

La prueba `contrato_ejemplos` (puerto 18083, `-DMOTOR_PUERTO_CONTRATO=...`) valida cada ejemplo de
`api/openapi.yaml` contra su esquema y comprueba que el motor lo reproduce: cada petición de
ejemplo devuelve, idéntico, el 200 del mismo nombre, y cada error que se puede provocar (422,
400, 413, 415, 404) devuelve su ejemplo, salvo el `trace_id`. Necesita PyYAML y jsonschema
(`apt install python3-yaml python3-jsonschema`); sin ellos, `ctest` la marca como omitida.

### Probar las rutas

Con el motor en marcha (las respuestas son las reales):

```
curl -s -X POST localhost:8082/api/v1/normalizar -H 'Content-Type: application/json' \
  -d '{"valores":["  maría   elena ","Núñez","de la Cruz"]}'
# {"normalizados":["MARIA ELENA","NUÑEZ","DE LA CRUZ"]}

curl -s -X POST localhost:8082/api/v1/comparar -H 'Content-Type: application/json' \
  -d '{"a":{"id":"A1","nombres":"José","apellido_paterno":"Quispe","apellido_materno":"Mamani"},
       "b":{"id":"B1","nombres":"JOSE","apellido_paterno":"QUISPE"}}'
# {"algoritmo":"jw-ponderado-1","campos":{"apellido_materno":null,"apellido_paterno":1.0,"nombres":1.0},"total":1.0}

curl -s -X POST localhost:8082/api/v1/agrupar -H 'Content-Type: application/json' \
  -d '{"umbral":0.92,"registros":[
        {"id":"A1","nombres":"José","apellido_paterno":"Quispe","fecha_nacimiento":"1985-03-14"},
        {"id":"B1","nombres":"JOSE","apellido_paterno":"QUISPE"},
        {"id":"C1","nombres":"Rosa","apellido_paterno":"Flores"}]}'
# {"algoritmo":"jw-ponderado-1","grupos":[["A1","B1"]],"pares":[{"a":"A1","b":"B1","score":1.0}]}
```

Una entrada inválida da **422** con un error por campo (`errors[].pointer` es un JSON Pointer).
Por ejemplo, `"fecha_nacimiento":"1990-02-30"` en `b` da
`{"pointer":"#/b/fecha_nacimiento","detail":"la fecha no existe en el calendario"}`.

### ThreadSanitizer

El servidor usa varios hilos:

```
cmake -B build-tsan -DMOTOR_TSAN=ON
cmake --build build-tsan
setarch "$(uname -m)" -R ctest --test-dir build-tsan --output-on-failure
```

`setarch -R` desactiva la aleatorización de direcciones: con kernels recientes
(`vm.mmap_rnd_bits=32`) el TSan de GCC 12 a 14 aborta con `unexpected memory mapping`. No se
combina con `MOTOR_SANITIZERS` ni `MOTOR_COBERTURA`.

## Imagen Docker (MOT-11)

Multi-etapa: compila en `debian:13-slim` y corre en `gcr.io/distroless/cc-debian13:nonroot`
(glibc y libstdc++, sin shell ni gestor de paquetes) con el usuario `nonroot` (65532). Ocupa
**44,5 MB**; el límite es 50 MB y lo comprueba la CI.

El contexto es la raíz del repo, porque el motor compila `chassis/libs/cpp`:

```
docker build -f services/motor-coincidencias/Dockerfile -t motor-coincidencias .
docker run --rm -p 8082:8082 motor-coincidencias        # en otra terminal: curl localhost:8082/health
docker compose -f deploy/docker-compose.yml up -d --build motor-coincidencias   # con el resto del sistema
```

- **HEALTHCHECK:** `motor --salud`, porque la imagen no tiene shell ni curl.
- **Contexto:** solo entra lo que lista `Dockerfile.dockerignore` (lista blanca).
- **Sin pruebas:** se compila con `-DMOTOR_PRUEBAS=OFF`, sin GoogleTest ni `tests/`.
- **Por qué no Alpine:** pesa 18 MB, pero con musl `/agrupar` de 10 000 registros tarda
  ≈ 35 % más (3,5 s frente a 2,6 s, medido con las dos imágenes).
- **Bases fijadas por digest:** Dependabot propone los digests nuevos cada lunes.
- **CI:** `imagen-motor-coincidencias.yml` usa el workflow reutilizable de G1: usuario no root,
  HEALTHCHECK, contenedor `healthy`, máximo 50 MB, Trivy y SBOM. Publica en GHCR en `main` y con
  los tags `motor-coincidencias-v*`.

## Cobertura

Requiere [gcovr](https://gcovr.com) (`pipx install gcovr`). Un solo comando compila con
`--coverage`, ejecuta las pruebas y genera el reporte:

```
CC=gcc-12 CXX=g++-12 cmake -B build-cov -DMOTOR_COBERTURA=ON && cmake --build build-cov --target cobertura
```

- Muestra en la consola la cobertura por archivo, con las líneas sin cubrir.
- Deja el reporte HTML con el código anotado en `build-cov/cobertura/index.html`.
- Falla si la cobertura de líneas baja del 70 % (`-DMOTOR_COBERTURA_MIN=<n>` lo cambia). Usa las
  mismas opciones de gcovr que la CI.

gcov tiene que ser de la misma versión que el compilador: con `g++-12`, el `gcov` por defecto de
Ubuntu 22.04 (11.x) no lee los datos y gcovr falla. CMake elige el que acompaña al compilador
(`gcov-12`, o `llvm-cov gcov` con Clang) y avisa si la versión no coincide. Clang cuenta las
líneas de otra forma, así que su porcentaje no es comparable con el de GCC. La CI mide con GCC.

No se combina con `MOTOR_SANITIZERS`: usa un directorio de build distinto para cada uno.

## Compilar con sanitizers (ASan + UBSan)

```
cmake -B build-san -DMOTOR_SANITIZERS=ON
cmake --build build-san
ctest --test-dir build-san --output-on-failure
```

Con `-fno-sanitize-recover=undefined`, cualquier comportamiento indefinido
aborta el proceso: un test que pasa bajo sanitizers es evidencia real, no
suerte. Es el mismo modo que corre el job de sanitizers de la CI.

## Memoria y comportamiento indefinido en CI (MOT-16)

Dos jobs vigilan la memoria en cada PR del motor, con el criterio de 0 errores en `main`:

- Sanitizers (ASan + UBSan): el job del workflow reutilizable de C++, con
  `-fno-sanitize-recover=undefined`.
- Valgrind (memcheck): el job `valgrind` de `ci-motor.yml` corre la suite completa con
  `--leak-check=full --errors-for-leak-kinds=definite,possible --error-exitcode=99
  --track-origins=yes`. Ve el binario sin reinstrumentar; su aporte propio son las
  lecturas de memoria sin inicializar (las fugas también las detecta ASan, que en Linux
  trae LeakSanitizer activado). En local:

```
cmake -B build -DCMAKE_BUILD_TYPE=Debug
cmake --build build
valgrind --tool=memcheck --leak-check=full --errors-for-leak-kinds=definite,possible --error-exitcode=99 --track-origins=yes ./build/tests/motor_tests
```

Hasta hoy, ASan, UBSan y Valgrind no han encontrado errores de memoria en el motor: la
línea base es limpia (suite completa con 0 errores y 0 fugas en ambos) y durante el PR
#147 se ejecutaron 20 000 entradas de bytes arbitrarios bajo ASan+UBSan sin un solo
error. Que el job detecta de verdad se comprobó con un control negativo: con una fuga
(`new` sin `delete`) y una lectura sin inicializar sembradas, los tests pasan pero
Valgrind reporta ambas con su origen y sale con 99.

Errores reales de este servicio encontrados por otras verificaciones y corregidos con
test:

- Umbral no inclusivo por punto flotante en `agrupar`: un total exacto de 23/25 = 0.92
  quedaba fuera con umbral 0.92 (`0.91999999999999993 < 0.92000000000000004`) y pares
  legítimos se perdían. Encontrado en la revisión del PR #147; en el repo lo fija el test
  `UmbralInclusivoSobreElScorePublicado` (los 20 000 pares de verificación fueron una
  comprobación aparte de ese PR); corregido comparando el score redondeado del contrato
  (`redondear_score`).
- Desviaciones del Jaro-Winkler canónico (strcmp95): el bono de prefijo se aplicaba con
  Jaro base <= 0.7 y las transposiciones impares no se truncaban. Encontradas por
  validación diferencial contra rapidfuzz y jellyfish: 435 discrepancias en 4766 casos
  antes del fix, 0 después (la cifra final es la que consta en el PR #147); corregidas en
  ese mismo PR.
- Contadores de cobertura corruptos con hilos (bug 68080 de GCC): gcov reportaba un
  contador negativo y gcovr abortaba al medir tests multihilo. Encontrado al medir la
  cobertura de la librería del chasis; corregido con `-fprofile-update=atomic` (PR #156).

## CI

El workflow [`ci-motor.yml`](../../.github/workflows/ci-motor.yml) se ejecuta en cada PR hacia
`main`. Si el PR toca el motor o `chassis/libs/cpp`:

- compila y prueba con GCC y Clang, mide la cobertura (mínimo 70 %) y corre los sanitizers,
  con el workflow reutilizable de C++ de la plataforma;
- compila y prueba con **CMake 3.22 y GCC 12**, las versiones mínimas declaradas;
- corre clang-tidy y cppcheck (ver [Análisis estático](#análisis-estático-mot-13));
- comprueba que el motor reproduce los ejemplos del contrato (`contrato_ejemplos`, con PyYAML y
  jsonschema instalados: aquí no se puede omitir);
- verifica los pacts de `pacts/` contra el motor real (ver [Pact como proveedor](#pact-como-proveedor-mot-09));
- si cambia `api/`, revisa el contrato con Spectral.

El check obligatorio es **Motor · Resultado**: falla si algún job falla y pasa si los jobs no aplican al
cambio.

Para reproducir en local el job de versiones mínimas:

```
docker run --rm -v "$PWD":/src:ro ubuntu:22.04 bash -c '
  apt-get update && apt-get install -y --no-install-recommends cmake g++-12 make ca-certificates &&
  cp -r /src /w && cd /w && rm -rf build &&
  CC=gcc-12 CXX=g++-12 cmake -S . -B build && cmake --build build --parallel &&
  ctest --test-dir build --output-on-failure'
```

## Análisis estático (MOT-13)

El job **Análisis estático (clang-tidy, cppcheck)** revisa el código de producción: `src/` del
motor y `chassis/libs/cpp`. Las pruebas quedan fuera porque sus avisos son falsos positivos de
GoogleTest (un `optional` usado tras `ASSERT_TRUE`, el registro estático de cada `TEST`).

- **clang-tidy 18** con `bugprone-*` y `cert-*`, reglas en [`.clang-tidy`](.clang-tidy). Todo aviso es un
  error. `bugprone-easily-swappable-parameters` avisa desde 3 parámetros contiguos del mismo
  tipo, no desde 2.
- **cppcheck 2.13** con `warning`, `performance` y `portability`.

Una excepción va en la línea, con su motivo: `// NOLINTNEXTLINE(<check>): <motivo>` o
`// cppcheck-suppress <id>` (hoy hay una de cada: la división entera de Jaro y `leer_o`).

Para correrlo en local, desde esta carpeta (monta el repositorio en solo lectura):

```
docker run --rm -v "$PWD/../..":/src:ro ubuntu:24.04 bash -c '
  apt-get update && apt-get install -y --no-install-recommends \
    clang-tidy cppcheck cmake g++ make ca-certificates &&
  cd /src/services/motor-coincidencias &&
  cmake -B /tmp/build -DCMAKE_EXPORT_COMPILE_COMMANDS=ON &&
  run-clang-tidy -p /tmp/build -config-file "$PWD/.clang-tidy" -quiet \
    "/(services/motor-coincidencias|chassis/libs/cpp)/src/" &&
  cppcheck --error-exitcode=1 --inline-suppr --quiet --std=c++20 \
    --enable=warning,performance,portability \
    -I src -I ../../chassis/libs/cpp/include src ../../chassis/libs/cpp/src'
```

## Calidad

Umbrales comprometidos para este servicio (MOT-01):

| Criterio | Umbral |
|----------|--------|
| Cobertura de pruebas | >= 70 % (>= 80 % en `chassis/libs/cpp`) |
| Errores de sanitizers en `main` | 0 |
| Avisos de clang-tidy (`bugprone-*`, `cert-*`) y de cppcheck | 0 |
| Rendimiento de comparación | >= 50 000 comparaciones/s |
| `POST /agrupar` con 10 000 registros | < 2 s |
| Tamaño de la imagen Docker | < 50 MB |

### Complejidad ciclomática (MOT-14)

Las 3 funciones más complejas del motor se refactorizaron sin cambiar el comportamiento
(medido con [lizard](https://pypi.org/project/lizard/); SonarCloud contrastará cuando PLT-23
esté en línea):

| Función | CCN antes | CCN después | Cómo |
|---------|----------:|------------:|------|
| `dominio::agrupar` | 19 | 6 | fases extraídas: normalizar el lote, separar por año, evaluar candidatos por plantilla (sin `std::function` en el camino caliente), armar grupos |
| `api::revisar_fecha` | 18 | 6 | parseo `AAAA-MM-DD` y `dias_del_mes` como helpers propios |
| `api::es_espacio_ecma` | 16 | 3 | la cadena de `\|\|` como tabla de puntos + rango U+2000..200A |

La equivalencia se verificó con la suite completa (150 pruebas), un differential del binario
pre y post refactor (233 casos: 200 lotes aleatorios y 33 bordes de fechas, espacios e ids,
0 discrepancias) y los benchmarks de `agrupar` (sin regresión: 219 ms / 1377 ms en 10 000 con
5 % / 50 % sin fecha). Para medir en local:

```
pip install lizard && lizard src/ -l cpp
```

### SLIs del motor (MOT-19)

`GET /metrics` expone, además de las métricas del chasis, el SLI propio del motor:

- Latencia de `/agrupar`: ya la da el chasis,
  `http_request_duration_seconds{route="/api/v1/agrupar"}`.
- Tamaño de lote: `motor_agrupar_lote_registros` (histograma propio, buckets 1 a 10 000, el
  límite del contrato). Solo lo alimentan los `/agrupar` con 200; la serie existe desde el
  arranque para que Grafana la vea aunque no haya lotes.

Prometheus ya recoge `motor-coincidencias:8082` (`deploy/observability/prometheus`), así que
ambos aparecen en Grafana. Consultas de referencia:

```
# p95 de la latencia de /agrupar (SLO <= 300 ms no aplica: su presupuesto es < 2 s con 10 000)
histogram_quantile(0.95, sum by (le)
  (rate(http_request_duration_seconds_bucket{service="motor-coincidencias",route="/api/v1/agrupar"}[5m])))

# p95 del tamaño de lote
histogram_quantile(0.95, sum by (le) (rate(motor_agrupar_lote_registros_bucket[5m])))
```

El histograma se implementa en [`src/api/sli.hpp`](src/api/sli.hpp); el chasis lo publica por
el campo `metricas_extra` de `PiezasChasis`.

## Contrato (API)

El contrato está en [`api/openapi.yaml`](api/openapi.yaml) (OpenAPI 3.1). Se escribe **antes**
de implementar (ADR 0006): `padron-ciudadano` pudo programar contra un mock del contrato antes de
que existiera el motor. Sus ejemplos son respuestas reales del motor: la prueba
`contrato_ejemplos` lo verifica en cada PR.

| Operación | Para qué |
|-----------|----------|
| `POST /api/v1/normalizar` | Lista de nombres crudos → lista normalizada, en el mismo orden |
| `POST /api/v1/comparar` | Dos registros → score por campo y total |
| `POST /api/v1/agrupar` | Lote de hasta 10 000 registros + `umbral` → pares sobre el umbral y grupos |
| `GET /health`, `GET /ready`, `GET /metrics` | Salud y métricas del chasis |

Las tres operaciones de `/api/v1` son seguras e idempotentes y se pueden reintentar ante errores
de conexión, 502, 503 y 504. Los errores usan Problem Details (RFC 9457); el tipo propio está
documentado en [`api/problemas.md`](api/problemas.md).

### Revisar el contrato (lint)

Desde `services/motor-coincidencias/api`, con las reglas de [`.spectral.yaml`](api/.spectral.yaml):

```
docker run --rm -v "$PWD":/w -w /w stoplight/spectral:6 lint openapi.yaml
```

Spectral marca como error cualquier ejemplo que no cumpla su esquema.

### Levantar el mock

Desde `services/motor-coincidencias/api`:

```
docker run --rm -p 4010:4010 -v "$PWD":/w stoplight/prism:5 mock -m false -h 0.0.0.0 /w/openapi.yaml
```

La opción `-m false` es necesaria: con la imagen `stoplight/prism:5` (5.15.10), el modo
multiproceso por defecto falla al arrancar (`Cannot read properties of undefined (reading 'isPrimary')`).

El mock valida cada petición contra el contrato (responde 400, 415 o 422 igual que el motor) y
devuelve los ejemplos del contrato. Para elegir un escenario:

```
# Ejemplo concreto de la respuesta 200
curl -X POST localhost:4010/api/v1/comparar -H 'Content-Type: application/json' \
  -H 'Prefer: example=materno-ausente' \
  -d '{"a":{"id":"A1","nombres":"José","apellido_paterno":"Quispe"},"b":{"id":"B1","nombres":"JOSE","apellido_paterno":"QUISPE"}}'

# Otro código de respuesta (p. ej. sobrecarga)
curl -X POST localhost:4010/api/v1/agrupar -H 'Content-Type: application/json' \
  -H 'Prefer: code=503' -d '{"registros":[],"umbral":0.92}'
```

**Diferencias conocidas entre el mock y el motor:**

| Caso | Mock (Prism) | Motor |
|------|--------------|-------|
| Cuerpo con UTF-8 inválido | 200 (reemplaza el byte por U+FFFD) | 400 |
| `id` repetido dentro de un lote | 200 | 422 |
| Nombre con solo espacios duros (NBSP) | 422 | 422 cuando se corrija el NBSP en `normalizar` |
| Scores | Los del ejemplo, sea cual sea la entrada | Calculados |

### Cambiar el contrato

- Un cambio incompatible (quitar o renombrar un campo, endurecer una validación, exigir
  autenticación) se marca con `!` o `BREAKING CHANGE:` y lo aprueba el consumidor.
- Agregar un campo a una respuesta o un campo opcional a una petición es compatible.
- Si cambia la fórmula del score, cambia `algoritmo` y se avisa al padrón, que calibra su umbral
  con ella.

## Pact como proveedor (MOT-09)

El padrón (consumidor) graba en [`pacts/`](pacts/) lo que espera del motor; el job
**Pacts del motor como proveedor** de la CI (workflow reutilizable de PLT-17,
`chassis/build-logic/ci/pacts.md`) verifica cada pact contra el motor en ejecución con
`pact_verifier_cli`. Si un cambio del motor rompe lo que el padrón espera, el PR falla
antes del merge. Mientras la carpeta no exista o esté vacía, el job lo dice y pasa.

En local, con el motor corriendo:

```
curl -fsSL https://github.com/pact-foundation/pact-reference/releases/download/pact_verifier_cli-v1.4.0/pact-verifier-linux-x86_64.gz | gunzip > pact-verifier && chmod +x pact-verifier
./pact-verifier --dir pacts --provider-name motor-coincidencias --hostname localhost --port 8082
```

Los pacts no tienen `providerStates`: las interacciones de `/agrupar` son autosuficientes
(el motor no guarda estado), así que no hace falta `--state-change-url`.

## Fuzzing (MOT-18)

Fuzzing guiado por cobertura de `normalizar` y las primitivas de similitud, con libFuzzer
(requiere Clang). Además de crashes y errores de ASan+UBSan, el fuzzer verifica cuatro
propiedades en cada entrada: `normalizar` es idempotente, el score de `jaro_winkler` queda
en [0, 1], y `levenshtein` y `jaro_winkler` son simétricas; violar cualquiera cuenta como
crash. La simetría de `jaro_winkler` se validó antes como invariante exacto sobre 200 000
pares aleatorios (revisión del PR #171).

```
CC=clang-18 CXX=clang++-18 cmake -B build-fuzz -DMOTOR_FUZZING=ON
cmake --build build-fuzz
mkdir -p corpus-trabajo
./build-fuzz/fuzz/motor_fuzz_normalizar -max_total_time=600 corpus-trabajo fuzz/corpus
```

`fuzz/corpus/` trae las semillas (tildes, Ñ, partículas, NBSP, UTF-8 truncado e inválido);
el primer directorio es de trabajo y no se versiona. Las fuentes del dominio (la lista
`MOTOR_FUENTES_DOMINIO` del CMake raíz, compartida con `motor_dominio`) se compilan dentro
del target del fuzzer para que la cobertura las instrumente: enlazando la librería sin
instrumentar, el fuzzing es ciego (17 aristas, solo las del propio fuzzer, frente a ~280
instrumentado). Se midió también la alternativa de `-fsanitize=fuzzer-no-link` sobre una
librería instrumentada: cobertura y rendimiento idénticos, así que se mantiene la forma
simple con la lista compartida.

Resultado del criterio (sin crashes en 10 min): 397 482 ejecuciones en 601 s, 0 crashes,
0 violaciones de propiedades, 281 aristas cubiertas y 347 entradas interesantes
encontradas (entre ellas, libFuzzer redescubrió solo la partícula `DELOS`).

## Mutation testing (MOT-15)

Mide si las pruebas detectan cambios en la lógica (mutantes). Requiere `clang-18` y
`mull-18` ([repo apt de Mull](https://mull.readthedocs.io/)); la configuración está en
[`mull.yml`](mull.yml) y solo muta `src/domain`.

```
CC=clang-18 CXX=clang++-18 cmake -B build-mull -DCMAKE_CXX_FLAGS="-fpass-plugin=/usr/lib/mull-ir-frontend-18 -g -grecord-command-line -O0"
cmake --build build-mull
mull-runner-18 build-mull/tests/motor_tests
```

Resultado actual: 88 % de mutation score (criterio: >= 60 %), medido con Mull 0.39.1 /
LLVM 18.1.3. Los sobrevivientes están analizados uno por uno en el PR de MOT-15; son de
dos familias y ninguno indica una prueba faltante:

- Equivalentes estrictos: no cambian el comportamiento observable (p. ej. índices que
  caen en el terminador nulo de `basic_string`, que es un acceso definido, o un Jaro base
  que en `double` nunca iguala exactamente el umbral 0.7 del bono de Winkler).
- Observables solo con UTF-8 inválido: cambian cómo se decodifica un byte líder `0xC0` o
  una secuencia truncada. La API deberá rechazar ese cuerpo con 400 (contrato, decisión
  D7; llega con MOT-08); mientras tanto el dominio es total y no tiene UB con esas
  entradas (verificado con sanitizers).

Si un cambio en `src/domain` baja el score o revive un mutante no documentado, falta una
prueba.

## Benchmarks (MOT-17)

Microbenchmarks del dominio con Google Benchmark (1.9.1, fijado por SHA-256). Siempre en
Release y nunca junto con sanitizers:

```
cmake -B build-bench -DMOTOR_BENCHMARKS=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build-bench
./build-bench/bench/motor_bench
```

Referencia en un Ryzen de escritorio (los numeros absolutos varian por maquina; lo que se
vigila es la proporcion):

| Benchmark | Tiempo |
|-----------|-------:|
| `normalizar` | ~250 ns |
| `jaro_winkler` / `levenshtein` | ~220-270 ns |
| `comparar` | ~800 ns (~1.2 M comparaciones/s; umbral: >= 50 000) |
| `agrupar` 10 000, 5 % sin fecha | ~220 ms |
| `agrupar` 10 000, 50 % sin fecha | ~1.5 s (presupuesto: < 2 s) |

El argumento de `agrupar` es el porcentaje de registros sin fecha de nacimiento: es el
factor que mas pesa, porque un registro sin fecha se compara con todos los de su inicial.

### Prueba de carga HTTP (k6)

[`carga/motor.js`](carga/motor.js) mide el servicio completo (HTTP + validación + dominio) con
dos escenarios a la vez: `POST /comparar` a ritmo constante (50 rps por defecto) y
`POST /agrupar` con lotes de 10 000 registros en serie. Con el motor compilado en Release y
en marcha:

```
cmake -B build-rel -DCMAKE_BUILD_TYPE=Release && cmake --build build-rel --target motor
./build-rel/motor &
carga/correr-k6.sh        # k6 local si está instalado; si no, el contenedor grafana/k6
```

Sale con código 99 si no se cumple algún umbral: p95 de `/comparar` ≤ 300 ms (SLO del módulo),
p95 de `/agrupar` con 10 000 < 2 s y errores < 1 %. Un **503 con `Retry-After`** de `/agrupar`
es la respuesta de admisión del contrato (respuesta `Sobrecarga`), no un error: el escenario
espera ese tiempo y reintenta. El reporte queda en `carga/reportes/`.

Resultado de referencia (mismo Ryzen, 1 minuto, ambos escenarios a la vez):

| Escenario | Peticiones | p95 | Errores |
|-----------|-----------:|----:|--------:|
| `/comparar` a 50 rps | 3001 | 0.6 ms | 0 % |
| `/agrupar` 10 000 (5 % duplicados, 50 % sin fecha) | 40 | 1551 ms | 0 % |

El lote imita un padrón: nombres casi todos distintos (8000 combinaciones con acentos y Ñ) y
~5 % de duplicados con errata. Con pocos nombres repetidos miles de veces el blocking degenera
en bloques gigantes (millones de pares en la respuesta, ~10 s): ese es el peor caso
patológico, no la operación del servicio.

## Algoritmo de similitud (`jw-ponderado-1`)

Es el `algoritmo` que declaran las respuestas de `/comparar` y `/agrupar` (MOT-06):

- Cada campo (nombres, apellido paterno, apellido materno) se normaliza y se compara con
  Jaro-Winkler sobre code points UTF-8 (la Ñ cuenta como una letra).
- El total es la media con pesos iguales de los campos comparables. Un apellido materno
  ausente o `null` en cualquiera de los dos registros no se compara y no entra en el total.
- La fecha de nacimiento no entra en el score: se usa para el *blocking* de `/agrupar`
  (inicial del apellido paterno normalizado + año; un registro sin fecha se compara con
  todos los de su inicial).
- El umbral de `/agrupar` es inclusivo sobre el score publicado (redondeado a 4
  decimales), no sobre el valor crudo de punto flotante: un total exacto de 0.92 entra
  con umbral 0.92.

Límite conocido del *blocking*: dos registros de la misma persona con una errata en la
inicial del apellido paterno ("Quispe" / "Wuispe") o con el año de nacimiento distinto
(1985 / 1986, salvo que uno no tenga fecha) caen en bloques diferentes y no se comparan
nunca, aunque el resto de los campos coincida. Es el costo de no comparar todos contra
todos; el consumidor puede mitigarlo enviando sin fecha los registros de fecha dudosa.

Sobre "Levenshtein como desempate" (pregunta abierta del PR #143): la métrica se elige por
tipo de campo, no se mezclan en un mismo score. Jaro-Winkler es la adecuada para nombres de
persona (favorece el prefijo); Levenshtein normalizado está implementado en el dominio y es
la opción para campos largos de texto libre (p. ej. direcciones) si el contrato los incorpora.
Mezclar ambas en un campo cambiaría los scores de los ejemplos del contrato y obligaría a
renombrar el `algoritmo`.

## BDD (MOT-10)

[`features/agrupar_registros.feature`](features/agrupar_registros.feature) describe en Gherkin
(`# language: es`) cómo el motor reconoce a la misma persona en registros de distintos
ministerios: tildes y mayúsculas, erratas, campos ausentes, grupos transitivos y los dos
límites conocidos del *blocking* (año distinto y errata en la inicial del paterno). Los scores
de los escenarios son los que da el motor.

C++ no tiene un corredor de Gherkin como Behave, así que cada escenario es un `TEST_F` de
[`tests/bdd/test_agrupar_registros.cpp`](tests/bdd/test_agrupar_registros.cpp), sobre los casos
de uso y con pasos `dado_`, `cuando_` y `entonces_` que siguen el texto del escenario. El
comentario `// Escenario: <título>` de cada prueba repite el título del `.feature`, y la prueba
`bdd_trazabilidad` (un script de CMake) falla si un escenario no tiene prueba o si una prueba
nombra un escenario que no existe.

```
ctest --test-dir build -L bdd --output-on-failure   # solo los escenarios y la trazabilidad
```

Para agregar un escenario: escribirlo en el `.feature`, medir sus valores con el motor y
agregar su `TEST_F` con el mismo título en el comentario.

## Tareas

El backlog completo del servicio (MOT-01 a MOT-20) está en
`docs/proyecto/05-tareas/g3-motor-coincidencias.md` y en los issues del
repositorio.
