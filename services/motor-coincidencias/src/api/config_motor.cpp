#include "api/config_motor.hpp"

#include <cstdint>
#include <string>

#include "domain/servicio_info.hpp"

namespace motor::api {

namespace {

// Puerto del motor en deploy/docker-compose.yml.
constexpr std::uint16_t kPuertoPorDefecto = 8082;

}  // namespace

ated::chasis::Config leer_config_motor(const ated::chasis::LectorEntorno& entorno) {
  return ated::chasis::leer_config(std::string(dominio::nombre_servicio()),
                                   std::string(dominio::version_servicio()),
                                   kPuertoPorDefecto, entorno);
}

}  // namespace motor::api
