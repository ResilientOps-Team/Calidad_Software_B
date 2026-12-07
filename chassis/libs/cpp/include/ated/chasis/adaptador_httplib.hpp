#pragma once

#include <chrono>
#include <cstddef>
#include <cstdint>
#include <functional>
#include <string>
#include <string_view>

#include <httplib.h>

#include "ated/chasis/log.hpp"
#include "ated/chasis/metricas.hpp"
#include "ated/chasis/problema.hpp"
#include "ated/chasis/salud.hpp"
#include "ated/chasis/traza.hpp"

namespace ated::chasis {

// Limite del cuerpo de una peticion: 16 MiB, el del contrato del motor. Uno
// mayor recibe 413.
inline constexpr std::size_t kLimiteCuerpo = std::size_t{16} * 1024 * 1024;

// Etiqueta `route` de las peticiones que no coinciden con ninguna ruta: una
// sola serie en lugar de una por URL.
inline constexpr std::string_view kRutaDesconocida = "desconocida";

// Piezas del chasis que usa el adaptador. Deben vivir mas que el servidor.
struct PiezasChasis {
  Identidad identidad;
  Logger& logger;
  Metricas& metricas;
  const Disponibilidad& disponibilidad;
  // SLIs propios del servicio (MOT-19): texto en formato Prometheus 0.0.4,
  // terminado en salto de linea, que GET /metrics agrega tras las metricas
  // del chasis. Opcional. Se llama desde los hilos del servidor: debe poder
  // usarse en paralelo.
  std::function<std::string()> metricas_extra;
};

struct OpcionesHttp {
  std::size_t limite_cuerpo = kLimiteCuerpo;
  // Se llama desde los hilos del servidor: debe poder usarse en paralelo.
  FuenteAleatoria aleatoria = fuente_aleatoria_del_sistema();
};

// Instala el chasis en un servidor de cpp-httplib, antes de listen():
// - GET /health, /ready y /metrics;
// - la traza de cada peticion (de `traceparent` o nueva), que da trace_id_de();
// - errores como problem+json: ruta inexistente (404), cuerpo grande (413),
//   peticion mal formada (400) y excepcion (500), salvo que el handler ya haya
//   escrito un cuerpo;
// - una muestra de metricas y una linea de log por peticion, antes de enviar
//   la respuesta.
// Ocupa los handlers de pre-routing, error, excepcion y logger del servidor.
void instalar(httplib::Server& servidor, PiezasChasis piezas, OpcionesHttp opciones = {});

// trace_id de la peticion en curso, para los logs y errores de un handler.
// Lanza std::logic_error si el servidor no paso por instalar().
std::string_view trace_id_de(const httplib::Response& respuesta);

// Responde con un Problem Details: estado, cuerpo y Content-Type.
void responder_problema(httplib::Response& respuesta, const Problema& problema);

// Health check desde dentro del contenedor, para el HEALTHCHECK de una imagen
// sin shell ni curl: GET http://127.0.0.1:<puerto>/health. true solo si
// responde 200 antes de `timeout` (conexion, envio y lectura); cualquier otro
// estado, un error de red o el timeout dan false.
bool comprobar_salud(std::uint16_t puerto,
                     std::chrono::milliseconds timeout = std::chrono::seconds{2});

}  // namespace ated::chasis
