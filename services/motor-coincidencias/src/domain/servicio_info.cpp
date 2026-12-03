#include "domain/servicio_info.hpp"

namespace motor::dominio {

std::string_view nombre_servicio() { return "motor-coincidencias"; }

std::string_view version_servicio() { return MOTOR_VERSION; }

}  // namespace motor::dominio
