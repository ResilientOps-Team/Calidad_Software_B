cmake_minimum_required(VERSION 3.22)

project(motor_coincidencias
  VERSION 0.2.0  # x-release-please-version
  DESCRIPTION "Motor de coincidencias: normalizacion y similitud de nombres"
  LANGUAGES CXX
)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

# MOT-16: los jobs de CI compilan con MOTOR_SANITIZERS=ON; el binario de
# produccion se compila sin la opcion.
option(MOTOR_SANITIZERS "Compila con AddressSanitizer y UndefinedBehaviorSanitizer" OFF)
if(MOTOR_SANITIZERS)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=undefined -g -O1)
  add_link_options(-fsanitize=address,undefined)
endif()

# MOT-07: compila con instrumentacion de cobertura y agrega el target
# `cobertura` (gcovr), con las mismas opciones que el job de CI.
option(MOTOR_COBERTURA "Compila con --coverage y agrega el target cobertura (gcovr)" OFF)
set(MOTOR_COBERTURA_MIN 70 CACHE STRING "Cobertura minima de lineas (%) del target cobertura")
if(MOTOR_COBERTURA)
  if(MOTOR_SANITIZERS)
    message(FATAL_ERROR "MOTOR_COBERTURA y MOTOR_SANITIZERS no se combinan: usa un directorio de build para cada uno.")
  endif()
  add_compile_options(--coverage)
  add_link_options(--coverage)
endif()

# MOT-08: el servidor HTTP usa varios hilos. ThreadSanitizer no se combina con
# ASan (g++ lo rechaza al compilar).
option(MOTOR_TSAN "Compila con ThreadSanitizer" OFF)
if(MOTOR_TSAN)
  if(MOTOR_SANITIZERS OR MOTOR_COBERTURA)
    message(FATAL_ERROR "MOTOR_TSAN no se combina con MOTOR_SANITIZERS ni MOTOR_COBERTURA: usa un directorio de build para cada uno.")
  endif()
  add_compile_options(-fsanitize=thread -g -O1)
  add_link_options(-fsanitize=thread)
endif()

# Con hilos, los contadores de gcov no son atomicos y pueden quedar negativos
# (GCC bug 68080): gcovr aborta. Cubre MOTOR_COBERTURA y el job de CI, que pasa
# --coverage en CMAKE_CXX_FLAGS.
if(MOTOR_COBERTURA OR CMAKE_CXX_FLAGS MATCHES "--coverage")
  add_compile_options(-fprofile-update=atomic)
endif()

# MOT-11: la imagen Docker compila solo el servidor (-DMOTOR_PRUEBAS=OFF): sin
# tests/ en el contexto de build ni la descarga de GoogleTest.
option(MOTOR_PRUEBAS "Compila las pruebas (GoogleTest) y las registra en CTest" ON)
if(MOTOR_COBERTURA AND NOT MOTOR_PRUEBAS)
  message(FATAL_ERROR "MOTOR_COBERTURA necesita MOTOR_PRUEBAS=ON: la cobertura sale de las pruebas.")
endif()

# MOT-17: microbenchmarks del dominio. Se compilan aparte y en Release:
#   cmake -B build-bench -DMOTOR_BENCHMARKS=ON -DCMAKE_BUILD_TYPE=Release
option(MOTOR_BENCHMARKS "Compila los microbenchmarks (Google Benchmark)" OFF)
if(MOTOR_BENCHMARKS AND MOTOR_SANITIZERS)
  message(FATAL_ERROR "MOTOR_BENCHMARKS y MOTOR_SANITIZERS no se combinan: los sanitizers distorsionan la medida.")
endif()

# MOT-18: fuzzing de normalizar con libFuzzer (solo Clang):
#   CC=clang-18 CXX=clang++-18 cmake -B build-fuzz -DMOTOR_FUZZING=ON
option(MOTOR_FUZZING "Compila el fuzzer de normalizar (libFuzzer, requiere Clang)" OFF)

# Avisos comunes para todos los targets propios; no se propaga a dependencias
# descargadas (GoogleTest) porque cada target decide enlazarla.
add_library(motor_avisos INTERFACE)
target_compile_options(motor_avisos INTERFACE -Wall -Wextra -Wpedantic)
# Con ASan + UBSan, GCC da falsos -Wmaybe-uninitialized dentro del std::regex
# que usa httplib.h (10 en src/api/rutas.cpp); lo mismo que en el chasis (ver
# chassis/libs/cpp/CMakeLists.txt). Va despues de -Wall, que lo volveria a
# activar; la build normal lo mantiene.
if(MOTOR_SANITIZERS AND CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
  target_compile_options(motor_avisos INTERFACE -Wno-maybe-uninitialized)
endif()

# Lista unica de fuentes del dominio: la usan motor_dominio y el fuzzer (que
# las recompila instrumentadas); agregar un .cpp aqui alcanza para ambos.
set(MOTOR_FUENTES_DOMINIO
  src/domain/servicio_info.cpp
  src/domain/normalizador.cpp
  src/domain/similitud.cpp
  src/domain/comparador.cpp
  src/domain/agrupador.cpp
)

add_library(motor_dominio ${MOTOR_FUENTES_DOMINIO})
target_include_directories(motor_dominio PUBLIC src)
target_compile_definitions(motor_dominio PRIVATE MOTOR_VERSION="${PROJECT_VERSION}")
target_link_libraries(motor_dominio PRIVATE motor_avisos)

# Libreria del chasis (MOT-05): health, metricas, logs, traceparent y errores.
# Los sanitizers del motor se pasan al chasis, que ademas silencia los falsos
# -Wmaybe-uninitialized de GCC con ASan. Sin sus pruebas ni su ejemplo.
set(CHASIS_SANITIZERS ${MOTOR_SANITIZERS})
set(CHASIS_TSAN ${MOTOR_TSAN})
add_subdirectory(../../chassis/libs/cpp chasis EXCLUDE_FROM_ALL)

# Casos de uso (MOT-08): orquestan el dominio; la capa HTTP no lo llama directo.
add_library(motor_aplicacion
  src/application/nombres.cpp
  src/application/casos.cpp
)
target_link_libraries(motor_aplicacion PUBLIC motor_dominio PRIVATE motor_avisos)

# Capa HTTP (MOT-08): configuracion ATED_, lectura del cuerpo JSON y servidor
# con el chasis instalado. nlohmann/json llega con el chasis (FetchContent).
add_library(motor_api
  src/api/admision.cpp
  src/api/sli.cpp
  src/api/config_motor.cpp
  src/api/puntero.cpp
  src/api/lectura.cpp
  src/api/validacion.cpp
  src/api/conversion.cpp
  src/api/rutas.cpp
)
target_link_libraries(motor_api
  PUBLIC motor_aplicacion ated::chasis_httplib nlohmann_json::nlohmann_json
  PRIVATE motor_avisos)

add_executable(motor src/main.cpp)
target_link_libraries(motor PRIVATE motor_api motor_avisos)

if(PROJECT_IS_TOP_LEVEL)
  if(MOTOR_PRUEBAS)
    enable_testing()
    add_subdirectory(tests)
  endif()
  if(MOTOR_COBERTURA)
    include(cmake/cobertura.cmake)
  endif()
  if(MOTOR_BENCHMARKS)
    add_subdirectory(bench)
  endif()
  if(MOTOR_FUZZING)
    add_subdirectory(fuzz)
  endif()
endif()
