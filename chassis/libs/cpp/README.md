# Librería del chasis en C++ (`ated_chasis`)

Implementa los estándares de [`chassis/cross-cutting/`](../../cross-cutting/) para los servicios
C++ (hoy, `motor-coincidencias`). Se construye por partes en MOT-05: **traza** (hecha), errores
RFC 9457, logs JSON, métricas Prometheus y, al final, `/health`, `/ready` y el adaptador para
cpp-httplib. El núcleo no depende de HTTP y se prueba sin red.

```cmake
add_subdirectory(../../chassis/libs/cpp ${CMAKE_BINARY_DIR}/ated_chasis)
target_link_libraries(mi_servicio PRIVATE ated::chasis)
```

## Traza

Sigue [W3C Trace Context Level 1](https://www.w3.org/TR/trace-context/):

```cpp
const auto azar = ated::chasis::fuente_aleatoria_del_sistema();
// cabecera: valor de traceparent, o cadena vacía si no llega.
const auto traza = ated::chasis::traza_de_peticion(cabecera, azar);
```

- Una cabecera **inválida se ignora** y se inicia una traza nueva; nunca se rechaza la petición
  (secciones 3.2.2.3 y 4.3). Es inválida con mayúsculas o caracteres no hexadecimales, `trace-id`
  o `parent-id` en ceros, versión `ff` o una versión `00` que no mida 55 caracteres. Una versión
  superior se parsea como la `00` e ignora los campos extra (sección 3.2.4).
- El `trace-id` nuevo son 32 hexadecimales aleatorios en minúscula, nunca todo ceros. La fuente
  usa un generador por hilo y se inyecta (`FuenteAleatoria`) para que las pruebas sean
  deterministas. Si una fuente inyectada da solo ceros, tras `kIntentosTraceId` intentos se usa
  `000…01`: la función siempre termina.

## Compilar y probar

```
CC=gcc-12 CXX=g++-12 cmake -B build && cmake --build build && ctest --test-dir build --output-on-failure
```

- ASan y UBSan: `-DCHASIS_SANITIZERS=ON`, en otro directorio de build.
- Cobertura mínima: **80 %** de líneas (MOT-01). Se mide con gcovr, como en el motor.
- Requisitos: CMake ≥ 3.22 y C++20 (GCC 12+ o Clang 15+). GoogleTest 1.14.0 se descarga en la
  primera configuración, fijado por SHA-256.
