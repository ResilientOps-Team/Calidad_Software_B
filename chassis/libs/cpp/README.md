# Librería del chasis en C++ (`ated_chasis`)

Implementa los estándares de [`chassis/cross-cutting/`](../../cross-cutting/) para los servicios
C++ (hoy, `motor-coincidencias`). Se construye por partes en MOT-05: **traza**, **errores RFC 9457**,
**logs JSON**, **métricas Prometheus**, **configuración**, **`/health` y `/ready`** y el
**adaptador para cpp-httplib**. El núcleo (`ated::chasis`) no depende de HTTP y se prueba sin red;
el adaptador es un target aparte (`ated::chasis_httplib`).

```cmake
add_subdirectory(../../chassis/libs/cpp ${CMAKE_BINARY_DIR}/ated_chasis)
target_link_libraries(mi_servicio PRIVATE ated::chasis_httplib)  # o ated::chasis, sin HTTP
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

## Errores (Problem Details)

Sigue [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457):

```cpp
ated::chasis::Problema problema{404, "La ruta no existe.", traza.trace_id};
const auto cuerpo = ated::chasis::a_json(problema);
// Content-Type: ated::chasis::kTipoContenidoProblema ("application/problem+json")
```

- Siempre incluye `type`, `title`, `status` (número igual al código HTTP), `detail` y `trace_id`,
  que es lo que revisa la prueba de conformidad.
- Con `titulo` vacío usa la frase de RFC 9110 del código (`Content Too Large`, `Unprocessable
  Content`…), como pide la sección 4.2.1 de RFC 9457 para `about:blank`.
- `errors` (puntero JSON y detalle) aparece solo si hay errores, con un máximo de 100.
- Un texto con UTF-8 inválido no lanza excepción: se reemplaza por U+FFFD.

## Logs

Una línea JSON por evento con los 7 campos del
[estándar](../../cross-cutting/logging/ESTANDAR.md):

```cpp
ated::chasis::Logger log({"motor-coincidencias", "0.1.0", "centro"}, std::cout);
log.escribir(ated::chasis::Nivel::Info, traza.trace_id, "lote agrupado");  // de una petición
log.escribir(ated::chasis::Nivel::Info, "servidor escuchando");            // sin petición
```

- `timestamp` en UTC con milisegundos (`2026-12-04T21:15:30.123Z`).
- Un evento sin petición (arranque, apagado) lleva un `trace_id` nuevo: la prueba de
  conformidad exige uno válido en todas las líneas.
- Cada línea se escribe de una vez, protegida por un mutex y con `flush`: los hilos no mezclan
  líneas. Los saltos de línea del mensaje se escapan y el UTF-8 inválido pasa a U+FFFD.
- No pongas datos personales ni secretos en el mensaje.

## Métricas

`http_requests_total` y el histograma `http_request_duration_seconds`, con `service`, `route` y
`status`, en el formato de texto 0.0.4 de Prometheus
([estándar](../../cross-cutting/metrics/ESTANDAR.md)):

```cpp
ated::chasis::Metricas metricas("motor-coincidencias");          // una para todo el servidor
metricas.registrar("/api/v1/agrupar", 200, 0.42);                 // plantilla de la ruta
const auto cuerpo = metricas.exponer();  // Content-Type: kTipoContenidoMetricas
```

- Límites del histograma: los de los clientes oficiales de Prometheus más **0.3 y 2**, para
  medir el SLO de 300 ms y el timeout de 2 s sin interpolar dentro de un bucket ancho.
- `route` es la plantilla de la ruta, nunca la URL real: una serie por URL haría crecer la
  cardinalidad sin control.
- Se puede usar desde varios hilos: cada operación toma un mutex.
- Prometheus 3 guarda `le="2"` como `le="2.0"`: úsalo así en PromQL.

## Configuración

Solo variables `ATED_*` ([estándar](../../cross-cutting/config/ESTANDAR.md)):

```cpp
// Valores por defecto del servicio; la versión sale de su project(VERSION) de CMake.
const auto config = ated::chasis::leer_config(
    "motor-coincidencias", std::string(motor::dominio::version_servicio()), 8082);
// config.identidad (servicio, version, nodo) sirve para el Logger y para /health.
```

| Variable | Si falta o está vacía |
|----------|-----------------------|
| `ATED_SERVICE_NAME` | El nombre que pasa el servicio |
| `ATED_NODO` | `local` |
| `ATED_PORT` | El puerto que pasa el servicio |

- `ATED_PORT` debe ser un entero de 1 a 65535 sin espacios ni signos; si no, `leer_config` lanza
  `ErrorDeConfig` y el servicio no arranca.
- Lee el entorno con `std::getenv`: llámala al arrancar, antes de crear hilos. En las pruebas se
  le pasa un `LectorEntorno` falso.

## Salud

`/health` y `/ready` ([estándar](../../cross-cutting/health-check/ESTANDAR.md)), con el cuerpo
`{"status","service","version","node"}` y `Content-Type: application/json`:

```cpp
ated::chasis::Disponibilidad disponibilidad;      // empieza "no lista": /ready da 503
auto vivo = ated::chasis::salud(config.identidad);                           // 200, UP
auto listo = ated::chasis::preparacion(config.identidad, disponibilidad);    // 503, DOWN
disponibilidad.marcar_lista();      // al empezar a escuchar: /ready da 200, UP
disponibilidad.marcar_no_lista();   // al recibir SIGTERM: otra vez 503, DOWN
```

- `/health` no consulta dependencias: debe responder en menos de 200 ms.
- `Disponibilidad` es atómica: se puede marcar desde un hilo y consultar desde los del servidor.

## Adaptador para cpp-httplib

`instalar()` pone el chasis en un `httplib::Server` (cpp-httplib v0.70.0) antes de `listen()`:

```cpp
ated::chasis::Logger logger(config.identidad, std::cout);
ated::chasis::Metricas metricas(config.identidad.servicio);
ated::chasis::Disponibilidad disponibilidad;
httplib::Server servidor;
ated::chasis::instalar(servidor, {config.identidad, logger, metricas, disponibilidad});

servidor.Post("/api/v1/comparar", [](const httplib::Request& peticion, httplib::Response& respuesta) {
  // ... si los datos no son válidos:
  ated::chasis::responder_problema(respuesta, ated::chasis::Problema(
      422, "Los datos no cumplen el contrato.", std::string(ated::chasis::trace_id_de(respuesta))));
});
```

Qué hace con cada petición:

| Momento | Qué hace |
|---------|----------|
| Al llegar | Lee `traceparent` (o crea una traza nueva) y anota la hora de inicio |
| Ruta inexistente, cuerpo > 16 MiB, petición mal formada | 404, 413 o 400 como `application/problem+json` con `trace_id` |
| Excepción en un handler | Descarta la respuesta a medias y responde 500 como problem+json. El log dice en qué ruta, **sin** el texto de la excepción (puede traer datos de la petición) |
| Error que escribió el handler (p. ej. 422 con `responder_problema`) | Lo deja tal cual |
| Antes de enviar la respuesta | Registra la métrica y escribe una línea de log: `GET /health 200 0.1 ms`, nivel INFO (2xx-3xx), WARN (4xx) o ERROR (5xx) |

- `route` y el mensaje del log usan la **plantilla** de la ruta (`req.matched_route`), nunca la URL;
  las rutas inexistentes van como `desconocida`.
- `instalar()` ocupa los handlers de pre-routing, error, excepción y logger del servidor: no los
  reemplaces después.
- `logger`, `metricas` y `disponibilidad` deben vivir más que el servidor.
- cpp-httplib se compila sin TLS ni compresión: el motor es un servicio interno.

### Health check del contenedor

Una imagen mínima (sin shell ni curl) no puede usar `curl /health` como `HEALTHCHECK`.
`comprobar_salud()` lo hace desde el propio binario:

```cpp
// GET http://127.0.0.1:<puerto>/health: true solo con 200 antes del timeout.
bool sano = ated::chasis::comprobar_salud(config.puerto);                       // 2 s
bool sano_rapido = ated::chasis::comprobar_salud(config.puerto, std::chrono::milliseconds{500});
```

- El timeout es el total de la petición (conexión, envío y lectura): un servicio colgado da
  `false` en lugar de colgar el chequeo.
- Usa `127.0.0.1`, no `localhost`: no resuelve nombres en cada chequeo.
- El motor lo expone como `motor --salud` (MOT-11).

## Servidor de ejemplo y prueba de conformidad

[`ejemplo/servidor_ejemplo.cpp`](ejemplo/servidor_ejemplo.cpp) es un servidor mínimo con el chasis:
lee `ATED_*`, escribe los logs JSON en la salida estándar y, al recibir SIGTERM, pone `/ready` en
503 antes de parar. Es el blanco de la prueba de conformidad del chasis
([`chassis/tests`](../../tests/)):

```
build/chasis_ejemplo > logs.jsonl &
PYTHONPATH=../../tests/src python3.12 -m conformidad http://127.0.0.1:18090 --logs logs.jsonl
```

Escucha en el 18090 si no se fija `ATED_PORT`: ningún servicio de `deploy/docker-compose.yml` lo
usa (el 8090 es el de `app-tablero`).

`ctest` la corre sola ([`tests/conformidad.sh`](tests/conformidad.sh)): arranca el servidor, pasa
la prueba con `--logs`, lo apaga con SIGTERM y revisa también los logs del apagado. Necesita
Python 3.12 o más; si CMake no lo encuentra, la omite. Para indicarlo:
`-DPython3_EXECUTABLE=/ruta/a/python3.12`. En `ctest` el puerto también es el 18090
(`-DCHASIS_PUERTO_CONFORMIDAD=...`).

## Compilar y probar

```
CC=gcc-12 CXX=g++-12 cmake -B build && cmake --build build && ctest --test-dir build --output-on-failure
```

- ASan y UBSan: `-DCHASIS_SANITIZERS=ON`, en otro directorio de build.
- ThreadSanitizer: `-DCHASIS_TSAN=ON`, en otro directorio (no se combina con ASan). Con un kernel
  con ASLR de 32 bits (`vm.mmap_rnd_bits=32`, p. ej. Ubuntu con kernel 6.8), el TSan de GCC 12 y
  14 aborta con `unexpected memory mapping`: ejecuta
  `setarch "$(uname -m)" -R ctest --test-dir build-tsan` (en Docker hace falta
  `--security-opt seccomp=unconfined`).
- Cobertura mínima: **80 %** de líneas (MOT-01). Se mide con gcovr, como en el motor.
- **CI:** el gate `Librería del chasis C++` de `quality-gates.yml` corre todo lo anterior (GCC y
  Clang, cobertura ≥ 80 %, ASan+UBSan y TSan con `setarch -R`) cuando cambia `chassis/libs/cpp/`,
  `chassis/tests/` o `reutilizable-cpp.yml`. La CI del motor compila la librería, pero no corre
  estas pruebas: solo se registran cuando la librería es el proyecto principal.
- Requisitos: CMake ≥ 3.22 y C++20 (GCC 12+ o Clang 15+). GoogleTest 1.14.0 y nlohmann/json
  3.12.0 se descargan en la primera configuración, fijados por SHA-256.
