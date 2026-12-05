#include "ated/chasis/traza.hpp"

#include <algorithm>
#include <cstddef>

namespace ated::chasis {

namespace {

// Version 00: "vv-<32 hex>-<16 hex>-ff". Posiciones de cada campo.
constexpr std::size_t kLongitudVersion00 = 55;
constexpr std::size_t kInicioTraceId = 3;
constexpr std::size_t kLongitudTraceId = 32;
constexpr std::size_t kInicioParentId = 36;
constexpr std::size_t kLongitudParentId = 16;
constexpr std::size_t kInicioFlags = 53;

bool es_hex_minuscula(char c) { return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'); }

bool todo_hex_minuscula(std::string_view texto) {
  return std::all_of(texto.begin(), texto.end(), es_hex_minuscula);
}

bool todo_ceros(std::string_view texto) {
  return texto.find_first_not_of('0') == std::string_view::npos;
}

int valor_hex(char c) { return c <= '9' ? c - '0' : c - 'a' + 10; }

}  // namespace

std::optional<Traza> parsear_traceparent(std::string_view cabecera) {
  // Mas corta que la version 00: no se parsea (3.2.4).
  if (cabecera.size() < kLongitudVersion00) {
    return std::nullopt;
  }
  const auto version = cabecera.substr(0, 2);
  if (!todo_hex_minuscula(version) || version == "ff") {
    return std::nullopt;
  }
  // La 00 tiene longitud fija; una version superior puede traer mas campos,
  // separados por un guion despues de los flags (3.2.4).
  if (version == "00" && cabecera.size() != kLongitudVersion00) {
    return std::nullopt;
  }
  if (cabecera.size() > kLongitudVersion00 && cabecera[kLongitudVersion00] != '-') {
    return std::nullopt;
  }
  if (cabecera[2] != '-' || cabecera[kInicioParentId - 1] != '-' ||
      cabecera[kInicioFlags - 1] != '-') {
    return std::nullopt;
  }

  const auto trace_id = cabecera.substr(kInicioTraceId, kLongitudTraceId);
  const auto parent_id = cabecera.substr(kInicioParentId, kLongitudParentId);
  const auto flags = cabecera.substr(kInicioFlags, 2);
  if (!todo_hex_minuscula(trace_id) || !todo_hex_minuscula(parent_id) ||
      !todo_hex_minuscula(flags) || todo_ceros(trace_id) || todo_ceros(parent_id)) {
    return std::nullopt;
  }

  return Traza{std::string(trace_id), std::string(parent_id),
               static_cast<std::uint8_t>(valor_hex(flags[0]) * 16 + valor_hex(flags[1]))};
}

// Stubs: los tests de generacion fallan por asercion.
FuenteAleatoria fuente_aleatoria_del_sistema() {
  return [] { return std::uint64_t{0}; };
}

std::string nuevo_trace_id(const FuenteAleatoria& /*azar*/) { return std::string(32, '0'); }

Traza traza_de_peticion(std::string_view /*traceparent*/, const FuenteAleatoria& /*azar*/) {
  return Traza{};
}

}  // namespace ated::chasis
