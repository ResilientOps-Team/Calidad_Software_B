#pragma once

#include <cstdint>
#include <functional>
#include <optional>
#include <stdexcept>
#include <string>
#include <string_view>

#include "ated/chasis/log.hpp"

namespace ated::chasis {

// Configuracion comun de los servicios (chassis/cross-cutting/config/ESTANDAR.md):
// se lee solo de variables de entorno con prefijo ATED_.
struct Config {
  Identidad identidad;  // ATED_SERVICE_NAME, version del servicio y ATED_NODO
  std::uint16_t puerto = 0;  // ATED_PORT
};

// Valor de una variable de entorno, o nullopt si no esta definida. Inyectable
// para probar sin tocar el entorno del proceso.
using LectorEntorno = std::function<std::optional<std::string>(const std::string& nombre)>;

// Lee el entorno real del proceso (std::getenv). Pensado para el arranque, antes
// de crear hilos.
LectorEntorno entorno_del_sistema();

// Nodo cuando falta ATED_NODO: /health nunca debe mostrar un campo vacio.
inline constexpr std::string_view kNodoPorDefecto = "local";

// Configuracion invalida: el servicio debe fallar al arrancar, no despues.
class ErrorDeConfig : public std::runtime_error {
 public:
  using std::runtime_error::runtime_error;
};

// Una variable vacia cuenta como ausente y toma el valor por defecto.
// ATED_PORT debe ser un entero decimal de 1 a 65535; si no, lanza ErrorDeConfig.
Config leer_config(std::string servicio_por_defecto, std::string version,
                   std::uint16_t puerto_por_defecto,
                   const LectorEntorno& entorno = entorno_del_sistema());

}  // namespace ated::chasis
