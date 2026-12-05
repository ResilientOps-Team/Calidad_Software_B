#include "ated/chasis/metricas.hpp"

namespace ated::chasis {

// Stubs: los tests de metricas fallan por asercion.
std::string escapar_etiqueta(std::string_view valor) { return std::string(valor); }

Metricas::Metricas(std::string servicio, std::vector<double> limites)
    : servicio_(std::move(servicio)), limites_(std::move(limites)) {}

void Metricas::registrar(std::string_view /*ruta*/, int /*estado*/, double /*segundos*/) {}

std::string Metricas::exponer() const { return ""; }

}  // namespace ated::chasis
