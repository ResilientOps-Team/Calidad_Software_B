include(FetchContent)

# CMP0135 (CMake >= 3.24): fija la fecha de los archivos extraidos a la de
# extraccion. En 3.22-3.23 la politica no existe y el bloque se omite.
if(POLICY CMP0135)
  cmake_policy(SET CMP0135 NEW)
endif()

# Misma version que el motor, fijada por hash: si el archivo cambia, la
# descarga falla en lugar de compilar otro codigo.
FetchContent_Declare(
  googletest
  URL https://github.com/google/googletest/archive/refs/tags/v1.14.0.zip
  URL_HASH SHA256=1f357c27ca988c3f7c6b4bf68a9395005ac6761f034046e9dde0896e3aba00e4
)
set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

add_executable(chasis_tests
  test_traza.cpp
  test_problema.cpp
  test_log.cpp
  test_metricas.cpp
  test_config.cpp
  test_salud.cpp
  test_adaptador_httplib.cpp
)
# nlohmann/json tambien en las pruebas, para leer el JSON que genera la libreria.
target_link_libraries(chasis_tests
  PRIVATE ated_chasis ated_chasis_httplib chasis_avisos nlohmann_json::nlohmann_json GTest::gtest_main)

include(GoogleTest)
# PRE_TEST: los tests se listan al ejecutar ctest, no al compilar. Con un kernel
# con ASLR de 32 bits (vm.mmap_rnd_bits=32), el binario con TSan de GCC 12 y 14
# aborta ("unexpected memory mapping") salvo con `setarch -R`; asi al menos compila.
# NO_PRETTY_VALUES: el nombre de un caso parametrizado es el que le da el test
# (p. ej. .../Vacia), sin los bytes del parametro, que cambian en cada ejecucion
# y rompen `ctest --rerun-failed`.
gtest_discover_tests(chasis_tests DISCOVERY_MODE PRE_TEST NO_PRETTY_VALUES)

# Conformidad (chassis/tests, PLT-11) contra el servidor de ejemplo, con --logs.
# Necesita Python 3.12+ (requires-python del paquete); si no esta, se omite.
# Python3_FOUND y no Python3_Interpreter_FOUND: este sigue en TRUE si el unico
# Python encontrado es mas viejo (GoogleTest ya busco uno sin version).
find_package(Python3 3.12 COMPONENTS Interpreter)
if(Python3_FOUND AND TARGET chasis_ejemplo)
  set(CHASIS_PUERTO_CONFORMIDAD 18090 CACHE STRING "Puerto del servidor de ejemplo en la prueba de conformidad")
  add_test(NAME conformidad
    COMMAND sh ${CMAKE_CURRENT_SOURCE_DIR}/conformidad.sh $<TARGET_FILE:chasis_ejemplo>
            ${Python3_EXECUTABLE} ${PROJECT_SOURCE_DIR}/../../tests/src ${CHASIS_PUERTO_CONFORMIDAD})
  set_tests_properties(conformidad PROPERTIES TIMEOUT 60)
else()
  message(STATUS "Prueba de conformidad omitida: hace falta Python 3.12+ (-DPython3_EXECUTABLE=...)")
endif()
