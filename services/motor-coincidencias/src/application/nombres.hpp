#pragma once

#include <string_view>

namespace motor::aplicacion {

// Regla del contrato (MOT-03, D8): un nombre que queda vacio al normalizarlo no
// se puede comparar y se rechaza con 422.
bool queda_vacio_al_normalizar(std::string_view nombre);

}  // namespace motor::aplicacion
