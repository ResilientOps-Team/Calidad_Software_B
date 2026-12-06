include(FetchContent)

# Google Benchmark 1.9.1 fijado por SHA-256, como GoogleTest. Sin sus tests
# ni su dependencia de GTest.
set(BENCHMARK_ENABLE_TESTING OFF CACHE BOOL "" FORCE)
set(BENCHMARK_ENABLE_GTEST_TESTS OFF CACHE BOOL "" FORCE)
FetchContent_Declare(
  googlebenchmark
  URL https://github.com/google/benchmark/archive/refs/tags/v1.9.1.tar.gz
  URL_HASH SHA256=32131c08ee31eeff2c8968d7e874f3cb648034377dfc32a4c377fa8796d84981
)
FetchContent_MakeAvailable(googlebenchmark)

add_executable(motor_bench
  bench_dominio.cpp
)
target_link_libraries(motor_bench PRIVATE motor_dominio motor_avisos benchmark::benchmark_main)
