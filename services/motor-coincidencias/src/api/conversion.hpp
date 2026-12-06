#pragma once

#include <string>
#include <vector>

#include <nlohmann/json.hpp>

#include "application/casos.hpp"

namespace motor::api {

// Del cuerpo de la peticion a los tipos del dominio. Precondicion: el cuerpo ya
// paso la validacion (validacion.hpp); aqui no se revisa de nuevo.
std::vector<std::string> valores_de(const nlohmann::json& peticion);
dominio::RegistroPersona registro_de(const nlohmann::json& registro);
std::vector<dominio::RegistroPersona> registros_de(const nlohmann::json& peticion);

// De los resultados al cuerpo de la respuesta (esquemas *Respuesta del contrato).
nlohmann::json respuesta_normalizar(const std::vector<std::string>& normalizados);
nlohmann::json respuesta_comparar(const aplicacion::Comparacion& comparacion);
nlohmann::json respuesta_agrupar(const dominio::ResultadoAgrupacion& agrupacion);

}  // namespace motor::api
