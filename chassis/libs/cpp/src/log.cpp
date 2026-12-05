#include "ated/chasis/log.hpp"

#include <utility>

namespace ated::chasis {

// Stubs: los tests de logs fallan por asercion.
std::string_view nombre_nivel(Nivel /*nivel*/) { return ""; }

std::string timestamp_utc(std::chrono::system_clock::time_point /*instante*/) { return ""; }

std::string linea_log(std::chrono::system_clock::time_point /*instante*/, Nivel /*nivel*/,
                      const Identidad& /*identidad*/, std::string_view /*trace_id*/,
                      std::string_view /*mensaje*/) {
  return "";
}

Logger::Logger(Identidad identidad, std::ostream& salida, Reloj reloj, FuenteAleatoria azar)
    : identidad_(std::move(identidad)),
      salida_(salida),
      reloj_(std::move(reloj)),
      azar_(std::move(azar)) {}

void Logger::escribir(Nivel /*nivel*/, std::string_view /*trace_id*/,
                      std::string_view /*mensaje*/) {}

void Logger::escribir(Nivel /*nivel*/, std::string_view /*mensaje*/) {}

}  // namespace ated::chasis
