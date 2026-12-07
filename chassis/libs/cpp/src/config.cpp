#include "ated/chasis/config.hpp"

#include <charconv>
#include <cstdlib>
#include <system_error>
#include <utility>

namespace ated::chasis {

namespace {

// Valor de la variable, o el de por defecto si falta o esta vacia.
// `por_defecto` va por valor a proposito: llega como temporal o con std::move y
// se devuelve movido; con const& habria una copia al devolverlo.
std::string leer_o(const LectorEntorno& entorno, const std::string& nombre,
                   std::string por_defecto) {  // cppcheck-suppress passedByValue
  auto valor = entorno(nombre);
  if (!valor || valor->empty()) {
    return por_defecto;
  }
  return std::move(*valor);
}

// Solo digitos decimales, de 1 a 65535. from_chars no acepta espacios ni '+',
// y con un tipo sin signo tampoco '-'.
std::uint16_t a_puerto(const std::string& texto) {
  unsigned long valor = 0;
  const auto* fin = texto.data() + texto.size();
  const auto [resto, error] = std::from_chars(texto.data(), fin, valor);
  if (error != std::errc{} || resto != fin || valor < 1 || valor > 65535) {
    throw ErrorDeConfig("ATED_PORT debe ser un entero de 1 a 65535, no \"" + texto + "\"");
  }
  return static_cast<std::uint16_t>(valor);
}

}  // namespace

LectorEntorno entorno_del_sistema() {
  return [](const std::string& nombre) -> std::optional<std::string> {
    const char* valor = std::getenv(nombre.c_str());
    if (valor == nullptr) {
      return std::nullopt;
    }
    return std::string(valor);
  };
}

Config leer_config(std::string servicio_por_defecto, std::string version,
                   std::uint16_t puerto_por_defecto, const LectorEntorno& entorno) {
  Config config;
  config.identidad.servicio = leer_o(entorno, "ATED_SERVICE_NAME", std::move(servicio_por_defecto));
  config.identidad.version = std::move(version);
  config.identidad.nodo = leer_o(entorno, "ATED_NODO", std::string(kNodoPorDefecto));
  const auto puerto = entorno("ATED_PORT");
  config.puerto = (puerto && !puerto->empty()) ? a_puerto(*puerto) : puerto_por_defecto;
  return config;
}

}  // namespace ated::chasis
