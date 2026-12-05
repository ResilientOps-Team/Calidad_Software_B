#include "ated/chasis/salud.hpp"

namespace ated::chasis {

// Stub para que los tests compilen y fallen por asercion.
void Disponibilidad::marcar_lista() noexcept {}
void Disponibilidad::marcar_no_lista() noexcept {}
bool Disponibilidad::lista() const noexcept { return true; }

const char* const kVacio = R"({"status":"","service":"","version":"","node":""})";

RespuestaSalud salud(const Identidad&) { return {0, kVacio}; }

RespuestaSalud preparacion(const Identidad&, const Disponibilidad&) { return {0, kVacio}; }

}  // namespace ated::chasis
