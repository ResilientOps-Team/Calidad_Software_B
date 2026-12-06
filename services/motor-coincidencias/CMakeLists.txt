cmake_minimum_required(VERSION 3.22)

project(motor_coincidencias
  VERSION 0.1.0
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

add_library(motor_dominio
  src/domain/servicio_info.cpp
  src/domain/normalizador.cpp
  src/domain/similitud.cpp
  src/domain/comparador.cpp
  src/domain/agrupador.cpp
)
target_include_directories(motor_dominio PUBLIC src)
target_compile_definitions(motor_dominio PRIVATE MOTOR_VERSION="${PROJECT_VERSION}")
target_link_libraries(motor_dominio PRIVATE motor_avisos)

if(PROJECT_IS_TOP_LEVEL)
  enable_testing()
  add_subdirectory(tests)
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
