#pragma once

#include <vector>

#include <nlohmann/json.hpp>

#include "ated/chasis/problema.hpp"

namespace motor::api {

// Validan un cuerpo ya leido (lectura.hpp) contra los esquemas de peticion de
// api/openapi.yaml y devuelven todos los errores, con su puntero en forma de
// fragmento URI. Sin errores, el cuerpo cumple el contrato.
//
// Orden: los arreglos por indice; dentro de un objeto, sus campos en el orden
// del contrato (en /agrupar, `umbral` antes que `registros`) y despues los que
// sobran. Cada campo da como mucho un error, el primero que falla.
std::vector<ated::chasis::ErrorDeCampo> validar_normalizar(const nlohmann::json& cuerpo);
std::vector<ated::chasis::ErrorDeCampo> validar_comparar(const nlohmann::json& cuerpo);
std::vector<ated::chasis::ErrorDeCampo> validar_agrupar(const nlohmann::json& cuerpo);

}  // namespace motor::api
