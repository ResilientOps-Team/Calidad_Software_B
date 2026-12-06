#include "api/sli.hpp"

namespace motor::api {

HistogramaLote::HistogramaLote(std::string servicio) : servicio_(std::move(servicio)) {}

// Stubs: las pruebas deben fallar por asercion.
void HistogramaLote::observar(std::size_t) {}

std::string HistogramaLote::exponer() const { return "\n"; }

}  // namespace motor::api
