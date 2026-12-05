#pragma once

#include <cstdint>
#include <optional>
#include <string>
#include <string_view>

namespace ated::chasis {

// Contexto de traza de W3C Trace Context Level 1
// (https://www.w3.org/TR/trace-context/).
struct Traza {
  std::string trace_id;    // 32 hex en minuscula, no todo ceros
  std::string parent_id;   // 16 hex en minuscula, no todo ceros
  std::uint8_t flags = 0;  // trace-flags; el bit 0 es "sampled"
};

// Parsea la cabecera `traceparent`. Devuelve nullopt si no es valida: la
// cabecera invalida se ignora y se inicia una traza nueva, nunca se rechaza
// la peticion (W3C Trace Context, secciones 3.2.2.3, 3.2.4 y 4.3).
std::optional<Traza> parsear_traceparent(std::string_view cabecera);

}  // namespace ated::chasis
