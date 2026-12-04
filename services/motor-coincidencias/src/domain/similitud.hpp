#pragma once

#include <string_view>

namespace motor::dominio {

// Similitud Jaro-Winkler entre dos cadenas ya normalizadas, en [0.0, 1.0].
// 1.0 = identicas, 0.0 = sin coincidencias. Prefijo comun (hasta 4) con
// peso 0.1, el estandar de Winkler.
double jaro_winkler(std::string_view a, std::string_view b);

}  // namespace motor::dominio
