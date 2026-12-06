#pragma once

#include "ated/chasis/config.hpp"

namespace motor::api {

// Configuracion del motor desde las variables ATED_ (estandar de configuracion
// del chasis). Sin ATED_SERVICE_NAME ni ATED_PORT: "motor-coincidencias" y el
// puerto 8082 de deploy/docker-compose.yml.
ated::chasis::Config leer_config_motor(
    const ated::chasis::LectorEntorno& entorno = ated::chasis::entorno_del_sistema());

}  // namespace motor::api
