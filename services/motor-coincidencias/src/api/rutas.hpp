#pragma once

#include <memory>
#include <string_view>

#include "api/admision.hpp"
#include "api/sli.hpp"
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
//
// `agrupar` limita los /agrupar simultaneos (los unicos caros): sin turno, la
// peticion recibe 503 con Retry-After. Las pruebas pasan la suya para ocupar
// el cupo.
//
// `lote`, si no es nulo, observa el tamaño de cada lote que /agrupar responde
// con 200 (SLI de MOT-19); el mismo objeto va en metricas_extra del chasis
// para que /metrics lo exponga.
void registrar_rutas(httplib::Server& servidor,
                     std::shared_ptr<Admision> agrupar =
                         std::make_shared<Admision>(limite_agrupar_por_defecto()),
                     std::shared_ptr<HistogramaLote> lote = nullptr);

}  // namespace motor::api
