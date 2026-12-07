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
  test_config_motor.cpp
  test_puntero.cpp
  test_lectura.cpp
  test_validacion.cpp
  test_casos.cpp
  test_conversion.cpp
  test_rutas.cpp
  test_admision.cpp
  test_sli.cpp
)
target_link_libraries(motor_tests PRIVATE motor_dominio motor_api motor_avisos GTest::gtest_main)
# La versión esperada sale de project(VERSION) igual que la del servicio, para que la prueba no se
# rompa cuando release-please sube la versión en CMakeLists.txt.
target_compile_definitions(motor_tests PRIVATE MOTOR_VERSION_ESPERADA="${PROJECT_VERSION}")

include(GoogleTest)
# PRE_TEST: las pruebas se listan al correr ctest, no al compilar. Con
# MOTOR_TSAN el binario aborta fuera de `setarch -R` en kernels con
# vm.mmap_rnd_bits=32, y el listado en POST_BUILD rompia la compilacion.
gtest_discover_tests(motor_tests DISCOVERY_MODE PRE_TEST)

# BDD (MOT-10): los escenarios de features/*.feature. bdd_trazabilidad
# comprueba que cada escenario tenga su TEST_F en bdd/ y al reves.
# `ctest -L bdd` corre solo esto.
add_executable(motor_bdd bdd/test_agrupar_registros.cpp)
target_link_libraries(motor_bdd PRIVATE motor_aplicacion motor_avisos GTest::gtest_main)
gtest_discover_tests(motor_bdd DISCOVERY_MODE PRE_TEST PROPERTIES LABELS bdd)
add_test(NAME bdd_trazabilidad
  COMMAND ${CMAKE_COMMAND} -DFEATURES=${PROJECT_SOURCE_DIR}/features
          -DPRUEBAS=${CMAKE_CURRENT_SOURCE_DIR}/bdd -P ${PROJECT_SOURCE_DIR}/cmake/bdd_trazabilidad.cmake)
set_tests_properties(bdd_trazabilidad PROPERTIES LABELS bdd)

# `motor --salud`, el HEALTHCHECK de la imagen (MOT-11), con el binario real.
set(MOTOR_PUERTO_SALUD 18084 CACHE STRING "Puerto del motor en la prueba de motor --salud")
add_test(NAME motor_salud
  COMMAND sh ${CMAKE_CURRENT_SOURCE_DIR}/salud.sh $<TARGET_FILE:motor> ${MOTOR_PUERTO_SALUD})
set_tests_properties(motor_salud PROPERTIES TIMEOUT 30)

# Conformidad del chasis (chassis/tests, PLT-11) contra el motor, con el mismo
# script que la libreria. Necesita Python 3.12+ (requires-python del paquete);
# si no esta, se omite. Python3_FOUND y no Python3_Interpreter_FOUND: este sigue
# en TRUE si el unico Python encontrado es mas viejo.
find_package(Python3 3.12 COMPONENTS Interpreter)
if(Python3_FOUND)
  set(MOTOR_PUERTO_CONFORMIDAD 18082 CACHE STRING "Puerto del motor en la prueba de conformidad")
  set(_chasis ${PROJECT_SOURCE_DIR}/../../chassis)
  add_test(NAME conformidad
    COMMAND sh ${_chasis}/libs/cpp/tests/conformidad.sh $<TARGET_FILE:motor>
            ${Python3_EXECUTABLE} ${_chasis}/tests/src ${MOTOR_PUERTO_CONFORMIDAD})
  set_tests_properties(conformidad PROPERTIES TIMEOUT 60)

  # Los ejemplos de api/openapi.yaml como pruebas: validos contra su esquema y
  # reproducidos por el motor. Sin PyYAML o jsonschema, el script sale con 77.
  set(MOTOR_PUERTO_CONTRATO 18083 CACHE STRING "Puerto del motor en la prueba de los ejemplos del contrato")
  add_test(NAME contrato_ejemplos
    COMMAND ${Python3_EXECUTABLE} ${CMAKE_CURRENT_SOURCE_DIR}/contrato_ejemplos.py
            $<TARGET_FILE:motor> ${PROJECT_SOURCE_DIR}/api/openapi.yaml ${MOTOR_PUERTO_CONTRATO})
  set_tests_properties(contrato_ejemplos PROPERTIES TIMEOUT 60 SKIP_RETURN_CODE 77)
else()
  message(STATUS "Pruebas de conformidad y del contrato omitidas: hace falta Python 3.12+ (-DPython3_EXECUTABLE=...)")
endif()
