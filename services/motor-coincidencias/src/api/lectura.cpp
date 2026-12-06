#include "api/lectura.hpp"

namespace motor::api {

// Stubs: las pruebas deben fallar por asercion.
Lectura leer_cuerpo(std::string_view, std::string_view) { return Rechazo{}; }

Rechazo rechazo_de_validacion(std::vector<ated::chasis::ErrorDeCampo>) { return {}; }

}  // namespace motor::api
