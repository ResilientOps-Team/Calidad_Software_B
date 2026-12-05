# Target `cobertura`: ejecuta las pruebas y genera el reporte con gcovr.
# Usa las mismas opciones que el job "Cobertura (gcovr)" de la CI.
#
# gcov debe ser exactamente el del compilador: con g++-12, el `gcov` por
# defecto de Ubuntu 22.04 (11.x) no lee los datos y gcovr falla. Por eso se
# busca primero en la carpeta del compilador (NAMES_PER_DIR + HINTS): en la
# imagen gcc:14 hay un g++ 14.4 en /usr/local/bin y un gcov-14 14.2 en /usr/bin.

string(REGEX MATCH "^[0-9]+" _motor_cxx_mayor "${CMAKE_CXX_COMPILER_VERSION}")
get_filename_component(_motor_cxx_dir "${CMAKE_CXX_COMPILER}" DIRECTORY)

if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU")
  find_program(MOTOR_GCOV NAMES gcov-${_motor_cxx_mayor} gcov
    NAMES_PER_DIR HINTS "${_motor_cxx_dir}")
  set(_motor_gcov_cmd "${MOTOR_GCOV}")
elseif(CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  find_program(MOTOR_GCOV NAMES llvm-cov-${_motor_cxx_mayor} llvm-cov
    NAMES_PER_DIR HINTS "${_motor_cxx_dir}")
  set(_motor_gcov_cmd "${MOTOR_GCOV} gcov")
else()
  message(FATAL_ERROR "MOTOR_COBERTURA solo admite GCC o Clang (compilador: ${CMAKE_CXX_COMPILER_ID}).")
endif()
if(NOT MOTOR_GCOV)
  message(FATAL_ERROR "No se encontro gcov/llvm-cov para ${CMAKE_CXX_COMPILER_ID} ${_motor_cxx_mayor}.")
endif()

execute_process(COMMAND "${MOTOR_GCOV}" --version
  OUTPUT_VARIABLE _motor_gcov_version ERROR_QUIET)
string(FIND "${_motor_gcov_version}" "${CMAKE_CXX_COMPILER_VERSION}" _motor_gcov_pos)
if(_motor_gcov_pos EQUAL -1)
  message(WARNING "${MOTOR_GCOV} no es de la version ${CMAKE_CXX_COMPILER_VERSION} del compilador; gcovr podria fallar.")
endif()

find_program(MOTOR_GCOVR gcovr)
if(NOT MOTOR_GCOVR)
  add_custom_target(cobertura
    COMMAND ${CMAKE_COMMAND} -E echo "No se encontro gcovr. Instalalo con 'pipx install gcovr' y vuelve a configurar."
    COMMAND ${CMAKE_COMMAND} -E false
    VERBATIM)
  return()
endif()

set(_motor_reporte "${CMAKE_BINARY_DIR}/cobertura")
add_custom_target(cobertura
  COMMAND ${CMAKE_COMMAND} -E rm -rf "${_motor_reporte}"
  COMMAND ${CMAKE_COMMAND} -E make_directory "${_motor_reporte}"
  COMMAND ${CMAKE_CTEST_COMMAND} --test-dir "${CMAKE_BINARY_DIR}" --output-on-failure
  # --delete borra los .gcda al terminar: cada ejecucion mide solo sus pruebas.
  COMMAND "${MOTOR_GCOVR}" --root . --filter src/ --exclude-throw-branches
          --gcov-executable "${_motor_gcov_cmd}" --delete
          --txt --print-summary
          --html-details "${_motor_reporte}/index.html"
          --html-title "Cobertura - motor de coincidencias"
          --fail-under-line "${MOTOR_COBERTURA_MIN}"
          "${CMAKE_BINARY_DIR}"
  COMMAND ${CMAKE_COMMAND} -E echo "Reporte HTML: ${_motor_reporte}/index.html"
  WORKING_DIRECTORY "${PROJECT_SOURCE_DIR}"
  DEPENDS motor_tests
  USES_TERMINAL
  VERBATIM)
