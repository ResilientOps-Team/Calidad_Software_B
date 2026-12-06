#pragma once

#include <string_view>

#include "ated/chasis/adaptador_httplib.hpp"

namespace motor::api {

// `type` del error 422 (api/problemas.md#validacion).
inline constexpr std::string_view kTipoValidacion =
    "https://github.com/ResilientOps-Team/Calidad_Software_B/blob/main/services/"
    "motor-coincidencias/api/problemas.md#validacion";

// Registra POST /api/v1/normalizar, /comparar y /agrupar (api/openapi.yaml) y,
// en esas rutas, 405 con `Allow: POST` para los demas metodos. El servidor ya
// debe tener el chasis instalado (ated::chasis::instalar): da el trace_id, el
// problem+json de los errores sin cuerpo y las metricas.
void registrar_rutas(httplib::Server& servidor);

}  // namespace motor::api
