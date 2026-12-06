#include "ated/chasis/traza.hpp"

#include <algorithm>
#include <cstddef>
#include <random>
#include <utility>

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

// 16 hex en minuscula, con ceros a la izquierda.
std::string a_hex(std::uint64_t valor) {
  constexpr char kDigitos[] = "0123456789abcdef";
  std::string texto(16, '0');
  for (auto pos = texto.rbegin(); pos != texto.rend(); ++pos, valor >>= 4) {
    *pos = kDigitos[valor & 0xF];
  }
  return texto;
}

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

FuenteAleatoria fuente_aleatoria_del_sistema() {
  return [] {
    thread_local std::mt19937_64 generador{std::random_device{}()};
    return generador();
  };
}

std::string nuevo_trace_id(const FuenteAleatoria& azar) {
  std::uint64_t alto = 0;
  std::uint64_t bajo = 0;
  for (std::size_t intento = 0; intento < kIntentosTraceId && alto == 0 && bajo == 0; ++intento) {
    alto = azar();
    bajo = azar();
  }
  // Solo con una fuente rota: 000...01 es un trace-id valido y la funcion termina.
  if (alto == 0 && bajo == 0) {
    bajo = 1;
  }
  return a_hex(alto) + a_hex(bajo);
}

Traza traza_de_peticion(std::string_view traceparent, const FuenteAleatoria& azar) {
  if (auto traza = parsear_traceparent(traceparent)) {
    return *std::move(traza);
  }
  return Traza{nuevo_trace_id(azar), "", 0};
}

}  // namespace ated::chasis
