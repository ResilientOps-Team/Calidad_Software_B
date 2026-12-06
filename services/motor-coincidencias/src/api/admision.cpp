#include "api/admision.hpp"

namespace motor::api {

// Stub para que las pruebas compilen y fallen por asercion.

Admision::Turno::Turno(Turno&& otro) noexcept : admision_(otro.admision_) {
  otro.admision_ = nullptr;
}

Admision::Turno::~Turno() = default;

Admision::Admision(std::size_t limite) : limite_(limite) {}

std::optional<Admision::Turno> Admision::pedir_turno() { return Turno(this); }

std::size_t Admision::en_curso() const { return 0; }

std::size_t limite_agrupar_por_defecto() { return 0; }

}  // namespace motor::api
