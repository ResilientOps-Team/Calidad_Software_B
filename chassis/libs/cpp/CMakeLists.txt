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
# Con sanitizers, GCC da falsos -Wmaybe-uninitialized (aqui, 20 dentro del
# std::regex que usa httplib.h). El manual de GCC lo advierte: "sanitizers tend
# to increase the rate of false positive warnings, most notably those around
# -Wmaybe-uninitialized" (Instrumentation Options). Va despues de -Wall, que lo
# volveria a activar; la build normal lo mantiene.
if(CHASIS_SANITIZERS AND CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
  target_compile_options(chasis_avisos INTERFACE -Wno-maybe-uninitialized)
endif()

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

# cpp-httplib v0.70.0 (solo cabecera), fijada por el SHA-256 del archivo del tag.
# Sin TLS ni compresion: el motor es un servicio interno que el gateway no
# publica (chassis/cross-cutting/security/ESTANDAR.md). Apagados aqui, httplib
# no enlaza OpenSSL, zlib, brotli ni zstd aunque esten instalados.
set(HTTPLIB_USE_OPENSSL_IF_AVAILABLE OFF)
set(HTTPLIB_USE_ZLIB_IF_AVAILABLE OFF)
set(HTTPLIB_USE_BROTLI_IF_AVAILABLE OFF)
set(HTTPLIB_USE_ZSTD_IF_AVAILABLE OFF)
set(HTTPLIB_INSTALL OFF)
# Sin getaddrinfo_a de glibc (activo por defecto): solo lo usa httplib::Client
# para resolver con timeout, y sus hilos siguen vivos al salir del proceso, lo
# que Valgrind reporta como "possibly lost". El servidor no lo necesita: la
# direccion de bind se resuelve sin timeout, con getaddrinfo.
set(HTTPLIB_USE_NON_BLOCKING_GETADDRINFO OFF)
FetchContent_Declare(
  httplib
  URL https://github.com/yhirose/cpp-httplib/archive/refs/tags/v0.70.0.tar.gz
  URL_HASH SHA256=8692d235059c79e96967688f172e9db0ae3a3aebceeeadbe8606f28418775a48
)
FetchContent_MakeAvailable(httplib)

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

# Adaptador para cpp-httplib, aparte: el nucleo no depende de HTTP.
add_library(ated_chasis_httplib src/adaptador_httplib.cpp)
add_library(ated::chasis_httplib ALIAS ated_chasis_httplib)
target_link_libraries(ated_chasis_httplib
  PUBLIC ated_chasis httplib::httplib
  PRIVATE chasis_avisos)

# Servidor de ejemplo: blanco de la prueba de conformidad (tests/conformidad.sh).
option(CHASIS_EJEMPLO "Compila el servidor de ejemplo" ${PROJECT_IS_TOP_LEVEL})
if(CHASIS_EJEMPLO)
  add_executable(chasis_ejemplo ejemplo/servidor_ejemplo.cpp)
  target_compile_definitions(chasis_ejemplo PRIVATE CHASIS_VERSION="${PROJECT_VERSION}")
  target_link_libraries(chasis_ejemplo PRIVATE ated_chasis_httplib chasis_avisos)
endif()

if(PROJECT_IS_TOP_LEVEL)
  enable_testing()
  add_subdirectory(tests)
endif()
