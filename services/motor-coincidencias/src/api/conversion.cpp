#include "api/conversion.hpp"

namespace motor::api {

// Stubs: las pruebas deben fallar por asercion.
std::vector<std::string> valores_de(const nlohmann::json&) { return {}; }
dominio::RegistroPersona registro_de(const nlohmann::json&) { return {}; }
std::vector<dominio::RegistroPersona> registros_de(const nlohmann::json&) { return {}; }
nlohmann::json respuesta_normalizar(const std::vector<std::string>&) { return {}; }
nlohmann::json respuesta_comparar(const aplicacion::Comparacion&) { return {}; }
nlohmann::json respuesta_agrupar(const dominio::ResultadoAgrupacion&) { return {}; }

}  // namespace motor::api
