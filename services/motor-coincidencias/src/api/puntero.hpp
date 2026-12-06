#pragma once

#include <string>
#include <string_view>
#include <vector>

namespace motor::api {

// JSON Pointer (RFC 6901) en forma de fragmento URI, como lo usa el miembro
// `pointer` de los errores 422 (api/problemas.md): {"registros", "3", "id"} ->
// "#/registros/3/id". Cada segmento se escapa (~ -> ~0, / -> ~1) y los bytes
// que no admite la regla `fragment` de RFC 3986 van como %XX (RFC 6901 §6).
std::string puntero_fragmento(const std::vector<std::string>& segmentos);

}  // namespace motor::api
