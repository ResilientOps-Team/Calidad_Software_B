#include "application/nombres.hpp"

#include "domain/normalizador.hpp"

namespace motor::aplicacion {

bool queda_vacio_al_normalizar(std::string_view nombre) {
  return dominio::normalizar(nombre).empty();
}

}  // namespace motor::aplicacion
