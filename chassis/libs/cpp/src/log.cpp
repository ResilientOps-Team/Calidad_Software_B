#include "ated/chasis/log.hpp"

#include <cstdio>
#include <ctime>
#include <utility>

#include <nlohmann/json.hpp>

namespace ated::chasis {

std::string_view nombre_nivel(Nivel nivel) {
  switch (nivel) {
    case Nivel::Debug: return "DEBUG";
    case Nivel::Info: return "INFO";
    case Nivel::Warn: return "WARN";
    case Nivel::Error: return "ERROR";
  }
  return "INFO";
}

std::string timestamp_utc(std::chrono::system_clock::time_point instante) {
  using namespace std::chrono;
  // floor (no duration_cast): trunca hacia abajo, tambien antes de 1970.
  const auto en_ms = floor<milliseconds>(instante.time_since_epoch());
  const auto en_s = floor<seconds>(en_ms);
  const auto ms = static_cast<int>((en_ms - en_s).count());

  // Sin std::format (GCC 12): gmtime_r es reentrante, a diferencia de gmtime.
  const auto segundos = static_cast<std::time_t>(en_s.count());
  std::tm fecha{};
  gmtime_r(&segundos, &fecha);
  char sin_ms[24];
  // No pueden truncar: "AAAA-MM-DDTHH:MM:SS" son 19 caracteres y, con ".mmmZ",
  // 24; los buffers son de 24 y 32.
  static_cast<void>(std::strftime(sin_ms, sizeof sin_ms, "%Y-%m-%dT%H:%M:%S", &fecha));
  char completo[32];
  static_cast<void>(std::snprintf(completo, sizeof completo, "%s.%03dZ", sin_ms, ms));
  return completo;
}

std::string linea_log(std::chrono::system_clock::time_point instante, Nivel nivel,
                      const Identidad& identidad, std::string_view trace_id,
                      std::string_view mensaje) {
  // ordered_json: los campos en el orden del estandar, empezando por timestamp.
  nlohmann::ordered_json linea;
  linea["timestamp"] = timestamp_utc(instante);
  linea["level"] = nombre_nivel(nivel);
  linea["service"] = identidad.servicio;
  linea["version"] = identidad.version;
  linea["node"] = identidad.nodo;
  linea["trace_id"] = trace_id;
  linea["message"] = mensaje;
  return linea.dump(-1, ' ', false, nlohmann::ordered_json::error_handler_t::replace);
}

Logger::Logger(Identidad identidad, std::ostream& salida, Reloj reloj, FuenteAleatoria azar)
    : identidad_(std::move(identidad)),
      salida_(salida),
      reloj_(std::move(reloj)),
      azar_(std::move(azar)) {}

void Logger::escribir(Nivel nivel, std::string_view trace_id, std::string_view mensaje) {
  // La linea se arma fuera del mutex; dentro solo se escribe, de una vez.
  auto linea = linea_log(reloj_(), nivel, identidad_, trace_id, mensaje);
  linea.push_back('\n');
  const std::lock_guard<std::mutex> bloqueo(mutex_);
  salida_ << linea;
  salida_.flush();  // stdout no es una terminal en un contenedor: sin esto se retrasa
}

void Logger::escribir(Nivel nivel, std::string_view mensaje) {
  escribir(nivel, nuevo_trace_id(azar_), mensaje);
}

}  // namespace ated::chasis
