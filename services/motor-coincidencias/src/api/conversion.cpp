#include "api/conversion.hpp"

#include <optional>

namespace motor::api {

namespace {

using nlohmann::json;

// Ausente y null significan lo mismo (contrato).
std::optional<std::string> opcional(const json& objeto, const char* campo) {
  const auto it = objeto.find(campo);
  if (it == objeto.end() || it->is_null()) {
    return std::nullopt;
  }
  return it->get<std::string>();
}

}  // namespace

std::vector<std::string> valores_de(const json& peticion) {
  return peticion.at("valores").get<std::vector<std::string>>();
}

dominio::RegistroPersona registro_de(const json& registro) {
  return {registro.at("id").get<std::string>(), registro.at("nombres").get<std::string>(),
          registro.at("apellido_paterno").get<std::string>(),
          opcional(registro, "apellido_materno"), opcional(registro, "fecha_nacimiento")};
}

std::vector<dominio::RegistroPersona> registros_de(const json& peticion) {
  const auto& registros = peticion.at("registros");
  std::vector<dominio::RegistroPersona> salida;
  salida.reserve(registros.size());
  for (const auto& registro : registros) {
    salida.push_back(registro_de(registro));
  }
  return salida;
}

json respuesta_normalizar(const std::vector<std::string>& normalizados) {
  return {{"normalizados", normalizados}};
}

json respuesta_comparar(const aplicacion::Comparacion& comparacion) {
  json campos{{"nombres", comparacion.nombres},
              {"apellido_paterno", comparacion.apellido_paterno},
              {"apellido_materno", nullptr}};
  if (comparacion.apellido_materno) {
    campos["apellido_materno"] = *comparacion.apellido_materno;
  }
  return {{"total", comparacion.total},
          {"campos", std::move(campos)},
          {"algoritmo", aplicacion::kAlgoritmo}};
}

json respuesta_agrupar(const dominio::ResultadoAgrupacion& agrupacion) {
  json pares = json::array();
  for (const auto& par : agrupacion.pares) {
    pares.push_back({{"a", par.a}, {"b", par.b}, {"score", par.score}});
  }
  return {{"grupos", agrupacion.grupos},
          {"pares", std::move(pares)},
          {"algoritmo", aplicacion::kAlgoritmo}};
}

}  // namespace motor::api
