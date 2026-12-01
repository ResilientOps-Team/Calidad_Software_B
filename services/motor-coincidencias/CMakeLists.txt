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

add_library(motor_dominio
  src/domain/servicio_info.cpp
)
target_include_directories(motor_dominio PUBLIC src)
target_compile_options(motor_dominio PRIVATE -Wall -Wextra -Wpedantic)

if(PROJECT_IS_TOP_LEVEL)
  enable_testing()
  add_subdirectory(tests)
endif()
