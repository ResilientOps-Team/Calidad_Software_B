#pragma once

#include <string>
#include <string_view>

namespace motor::dominio {

// Normaliza un nombre para comparación: mayúsculas, sin tildes (Ñ se
// conserva), espacios colapsados y partículas unificadas (DE LA, DEL...).
// La entrada se asume UTF-8.
std::string normalizar(std::string_view nombre);

}  // namespace motor::dominio
