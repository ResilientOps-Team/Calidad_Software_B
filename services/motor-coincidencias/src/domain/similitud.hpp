#pragma once

#include <cstddef>
#include <string_view>

namespace motor::dominio {

// Similitud Jaro-Winkler entre dos cadenas ya normalizadas, en [0.0, 1.0].
// 1.0 = identicas, 0.0 = sin coincidencias. Prefijo comun (hasta 4) con
// peso 0.1, el estandar de Winkler.
double jaro_winkler(std::string_view a, std::string_view b);

// Distancia de Levenshtein (ediciones: insertar, borrar, sustituir) sobre
// code points UTF-8: una letra multibyte (Ñ) cuenta como una sola edicion.
std::size_t levenshtein(std::string_view a, std::string_view b);

}  // namespace motor::dominio
