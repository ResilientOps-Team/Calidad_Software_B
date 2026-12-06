#include "ated/chasis/salud.hpp"

#include <nlohmann/json.hpp>

namespace ated::chasis {

namespace {

std::string cuerpo(std::string_view status, const Identidad& identidad) {
  nlohmann::ordered_json json;
  json["status"] = status;
  json["service"] = identidad.servicio;
  json["version"] = identidad.version;
  json["node"] = identidad.nodo;
  // replace: un byte UTF-8 invalido del entorno sale como U+FFFD en lugar de
  // lanzar type_error.316.
  return json.dump(-1, ' ', false, nlohmann::ordered_json::error_handler_t::replace);
}

}  // namespace

// release/acquire: quien lee "lista" ve lo que se hizo antes de marcarla.
void Disponibilidad::marcar_lista() noexcept { lista_.store(true, std::memory_order_release); }

void Disponibilidad::marcar_no_lista() noexcept {
  lista_.store(false, std::memory_order_release);
}

bool Disponibilidad::lista() const noexcept { return lista_.load(std::memory_order_acquire); }

RespuestaSalud salud(const Identidad& identidad) { return {200, cuerpo("UP", identidad)}; }

RespuestaSalud preparacion(const Identidad& identidad, const Disponibilidad& disponibilidad) {
  if (disponibilidad.lista()) {
    return {200, cuerpo("UP", identidad)};
  }
  return {503, cuerpo("DOWN", identidad)};
}

}  // namespace ated::chasis
