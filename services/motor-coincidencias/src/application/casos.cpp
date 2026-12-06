#include "application/casos.hpp"

namespace motor::aplicacion {

// Stubs: las pruebas deben fallar por asercion.
std::vector<std::string> normalizar_lote(const std::vector<std::string>&) { return {}; }

Comparacion comparar(const dominio::RegistroPersona&, const dominio::RegistroPersona&) { return {}; }

dominio::ResultadoAgrupacion agrupar(const std::vector<dominio::RegistroPersona>&, double) {
  return {};
}

}  // namespace motor::aplicacion
