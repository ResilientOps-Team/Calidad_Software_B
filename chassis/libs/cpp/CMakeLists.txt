cmake_minimum_required(VERSION 3.22)

# Libreria del chasis en C++ (MOT-05): traza, errores, logs, metricas y salud
# segun los estandares de chassis/cross-cutting/. La consume el motor con
# add_subdirectory(); las pruebas solo se compilan si es el proyecto principal.
project(ated_chasis
  VERSION 0.1.0
  DESCRIPTION "Libreria del chasis ATED-Peru para servicios C++"
  LANGUAGES CXX
)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(CHASIS_SANITIZERS "Compila con AddressSanitizer y UndefinedBehaviorSanitizer" OFF)
if(CHASIS_SANITIZERS)
  add_compile_options(-fsanitize=address,undefined -fno-sanitize-recover=undefined -g -O1)
  add_link_options(-fsanitize=address,undefined)
endif()

# ThreadSanitizer para las piezas que comparten estado entre hilos (log,
# metricas). No se combina con ASan: g++ lo rechaza al compilar.
option(CHASIS_TSAN "Compila con ThreadSanitizer" OFF)
if(CHASIS_TSAN)
  if(CHASIS_SANITIZERS)
    message(FATAL_ERROR "CHASIS_TSAN y CHASIS_SANITIZERS no se combinan: usa un directorio de build para cada uno.")
  endif()
  add_compile_options(-fsanitize=thread -g -O1)
  add_link_options(-fsanitize=thread)
endif()

# Las pruebas usan varios hilos. Con --coverage (como lo pasa el workflow de
# CI), los contadores de gcov no son atomicos y pueden quedar negativos (GCC
# bug 68080), y gcovr aborta. Con -fprofile-update=atomic la medida es estable.
if(CMAKE_CXX_FLAGS MATCHES "--coverage")
  add_compile_options(-fprofile-update=atomic)
endif()

add_library(chasis_avisos INTERFACE)
target_compile_options(chasis_avisos INTERFACE -Wall -Wextra -Wpedantic)

include(FetchContent)
# CMP0135 (CMake >= 3.24): fecha de extraccion en los archivos descargados.
if(POLICY CMP0135)
  cmake_policy(SET CMP0135 NEW)
endif()

# nlohmann/json 3.12.0: archivo de la release fijado por el SHA-256 que publican
# sus notas de version. Se usa solo dentro de la libreria (PRIVATE).
FetchContent_Declare(
  nlohmann_json
  URL https://github.com/nlohmann/json/releases/download/v3.12.0/json.tar.xz
  URL_HASH SHA256=42f6e95cad6ec532fd372391373363b62a14af6d771056dbfc86160e6dfff7aa
)
FetchContent_MakeAvailable(nlohmann_json)

find_package(Threads REQUIRED)

add_library(ated_chasis
  src/traza.cpp
  src/problema.cpp
  src/log.cpp
  src/metricas.cpp
  src/config.cpp
  src/salud.cpp
)
add_library(ated::chasis ALIAS ated_chasis)
target_include_directories(ated_chasis PUBLIC include)
target_link_libraries(ated_chasis
  PUBLIC Threads::Threads
  PRIVATE chasis_avisos nlohmann_json::nlohmann_json)

if(PROJECT_IS_TOP_LEVEL)
  enable_testing()
  add_subdirectory(tests)
endif()
