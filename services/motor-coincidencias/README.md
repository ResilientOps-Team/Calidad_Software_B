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
suerte. Es el mismo modo que usará el job de CI (MOT-16).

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
