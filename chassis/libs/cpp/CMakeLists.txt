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

add_library(chasis_avisos INTERFACE)
target_compile_options(chasis_avisos INTERFACE -Wall -Wextra -Wpedantic)

add_library(ated_chasis
  src/traza.cpp
)
add_library(ated::chasis ALIAS ated_chasis)
target_include_directories(ated_chasis PUBLIC include)
target_link_libraries(ated_chasis PRIVATE chasis_avisos)

if(PROJECT_IS_TOP_LEVEL)
  enable_testing()
  add_subdirectory(tests)
endif()
