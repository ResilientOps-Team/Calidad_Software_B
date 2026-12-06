# MOT-18: fuzzing con libFuzzer. Solo Clang lo trae; con otro compilador la
# configuracion falla con un mensaje claro.
if(NOT CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  message(FATAL_ERROR "MOTOR_FUZZING necesita Clang (libFuzzer): CC=clang-18 CXX=clang++-18")
endif()

# Las fuentes del dominio se compilan dentro del target: asi quedan
# instrumentadas con la cobertura de libFuzzer y el fuzzing es guiado, no
# ciego (enlazar motor_dominio sin instrumentar dejaria cov solo en el propio
# fuzzer). La lista viene del CMakeLists raiz: un .cpp nuevo del dominio entra
# solo, sin tocar este archivo (revision del PR #171).
list(TRANSFORM MOTOR_FUENTES_DOMINIO PREPEND ${PROJECT_SOURCE_DIR}/
     OUTPUT_VARIABLE _fuentes_dominio_fuzz)
add_executable(motor_fuzz_normalizar
  fuzz_normalizar.cpp
  ${_fuentes_dominio_fuzz}
)
target_include_directories(motor_fuzz_normalizar PRIVATE ${PROJECT_SOURCE_DIR}/src)
target_compile_definitions(motor_fuzz_normalizar PRIVATE MOTOR_VERSION="${PROJECT_VERSION}")
target_compile_options(motor_fuzz_normalizar PRIVATE
  -fsanitize=fuzzer,address,undefined -fno-sanitize-recover=undefined -g -O1)
target_link_options(motor_fuzz_normalizar PRIVATE -fsanitize=fuzzer,address,undefined)
target_link_libraries(motor_fuzz_normalizar PRIVATE motor_avisos)
