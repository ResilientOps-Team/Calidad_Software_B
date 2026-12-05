#include "ated/chasis/config.hpp"

namespace ated::chasis {

// Stub para que los tests compilen y fallen por asercion.
LectorEntorno entorno_del_sistema() {
  return [](const std::string&) -> std::optional<std::string> { return std::nullopt; };
}

Config leer_config(std::string, std::string, std::uint16_t, const LectorEntorno&) { return {}; }

}  // namespace ated::chasis
