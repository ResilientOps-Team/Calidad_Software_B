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
- Conexión a internet en la primera configuración (FetchContent descarga GoogleTest)

## Compilar y correr las pruebas

```
cmake -B build
cmake --build build
ctest --test-dir build --output-on-failure
```

## Compilar con sanitizers (ASan + UBSan)

```
cmake -B build-san -DMOTOR_SANITIZERS=ON
cmake --build build-san
ctest --test-dir build-san --output-on-failure
```

Con `-fno-sanitize-recover=undefined`, cualquier comportamiento indefinido
aborta el proceso: un test que pasa bajo sanitizers es evidencia real, no
suerte. Es el mismo modo que usará el job de CI (MOT-16).

## CI

El workflow [`ci-motor.yml`](../../.github/workflows/ci-motor.yml) se ejecuta en cada PR hacia
`main`. Si el PR toca el motor o `chassis/libs/cpp`:

- compila y prueba con GCC y Clang, mide la cobertura (mínimo 70 %) y corre los sanitizers,
  con el workflow reutilizable de C++ de la plataforma;
- compila y prueba con **CMake 3.22 y GCC 12**, las versiones mínimas declaradas;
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

## Calidad

Umbrales comprometidos para este servicio (MOT-01):

| Criterio | Umbral |
|----------|--------|
| Cobertura de pruebas | >= 70 % (>= 80 % en `chassis/libs/cpp`) |
| Errores de sanitizers en `main` | 0 |
| Rendimiento de comparación | >= 50 000 comparaciones/s |
| `POST /agrupar` con 10 000 registros | < 2 s |

## Tareas

El backlog completo del servicio (MOT-01 a MOT-20) está en
`docs/proyecto/05-tareas/g3-motor-coincidencias.md` y en los issues del
repositorio.
