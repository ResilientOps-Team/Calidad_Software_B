include(FetchContent)

# CMP0135 (CMake >= 3.24): fija la fecha de los archivos extraidos a la de
# extraccion. En 3.22-3.23 la politica no existe y el bloque se omite.
if(POLICY CMP0135)
  cmake_policy(SET CMP0135 NEW)
endif()

FetchContent_Declare(
  googletest
  URL https://github.com/google/googletest/archive/refs/tags/v1.14.0.zip
)
# Requerido en Windows para compartir el CRT; inocuo en Linux.
set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

add_executable(motor_tests
  test_servicio_info.cpp
  test_normalizador.cpp
  test_similitud.cpp
  test_comparador.cpp
  test_agrupador.cpp
)
target_link_libraries(motor_tests PRIVATE motor_dominio motor_avisos GTest::gtest_main)

include(GoogleTest)
gtest_discover_tests(motor_tests)
