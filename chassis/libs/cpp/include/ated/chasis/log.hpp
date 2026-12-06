#pragma once

#include <chrono>
#include <functional>
#include <mutex>
#include <ostream>
#include <string>
#include <string_view>

#include "ated/chasis/traza.hpp"

namespace ated::chasis {

// Logs JSON del chasis (chassis/cross-cutting/logging/ESTANDAR.md): una linea
// por evento en stdout con timestamp, level, service, version, node, trace_id
// y message.

enum class Nivel { Debug, Info, Warn, Error };

// "DEBUG", "INFO", "WARN" o "ERROR".
std::string_view nombre_nivel(Nivel nivel);

// Datos del servicio que van en cada linea (y en /health).
struct Identidad {
  std::string servicio;
  std::string version;
  std::string nodo;
};

using Reloj = std::function<std::chrono::system_clock::time_point()>;

// ISO-8601 en UTC con milisegundos: "2026-12-04T21:15:30.123Z".
std::string timestamp_utc(std::chrono::system_clock::time_point instante);

// Una linea JSON con los 7 campos, sin salto de linea al final. El UTF-8
// invalido se reemplaza por U+FFFD.
std::string linea_log(std::chrono::system_clock::time_point instante, Nivel nivel,
                      const Identidad& identidad, std::string_view trace_id,
                      std::string_view mensaje);

// Escribe lineas completas: cada una con una sola escritura protegida por un
// mutex, asi los hilos de un servidor no mezclan sus lineas.
class Logger {
 public:
  Logger(Identidad identidad, std::ostream& salida, Reloj reloj = std::chrono::system_clock::now,
         FuenteAleatoria azar = fuente_aleatoria_del_sistema());

  // Evento de una peticion: usa su trace_id.
  void escribir(Nivel nivel, std::string_view trace_id, std::string_view mensaje);

  // Evento sin peticion (arranque, apagado): usa un trace_id nuevo, porque la
  // prueba de conformidad exige un trace_id valido en todas las lineas.
  void escribir(Nivel nivel, std::string_view mensaje);

 private:
  Identidad identidad_;
  std::ostream& salida_;
  Reloj reloj_;
  FuenteAleatoria azar_;
  std::mutex mutex_;
};

}  // namespace ated::chasis
