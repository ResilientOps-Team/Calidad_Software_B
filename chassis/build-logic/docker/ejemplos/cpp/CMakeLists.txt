# Servicio mínimo para probar chassis/build-logic/docker/cpp.Dockerfile (no es un servicio real).
cmake_minimum_required(VERSION 3.22)
project(ejemplo_docker_cpp VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

add_executable(servicio src/main.cpp)
target_compile_options(servicio PRIVATE -Wall -Wextra -Wpedantic)
