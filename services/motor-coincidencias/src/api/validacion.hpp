#pragma once

#include <vector>

#include <nlohmann/json.hpp>

#include "ated/chasis/problema.hpp"

namespace motor::api {

// Valida un cuerpo ya leido (lectura.hpp) contra el esquema de peticion de
// api/openapi.yaml y devuelven todos los errores, con su puntero en forma de
// fragmento URI. Sin errores, el cuerpo cumple el contrato.
//
// Orden: los arreglos por indice; dentro de un objeto, sus campos en el orden
// del contrato y despues los que sobran. Cada campo da como mucho un error, el primero que falla.
std::vector<ated::chasis::ErrorDeCampo> validar_normalizar(const nlohmann::json& cuerpo);

}  // namespace motor::api
