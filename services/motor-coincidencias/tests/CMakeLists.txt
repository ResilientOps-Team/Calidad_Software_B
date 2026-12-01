include(FetchContent)

FetchContent_Declare(
  googletest
  URL https://github.com/google/googletest/archive/refs/tags/v1.14.0.zip
)
# Requerido en Windows para compartir el CRT; inocuo en Linux.
set(gtest_force_shared_crt ON CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(googletest)

add_executable(motor_tests
  test_servicio_info.cpp
)
target_link_libraries(motor_tests PRIVATE motor_dominio GTest::gtest_main)

include(GoogleTest)
gtest_discover_tests(motor_tests)
