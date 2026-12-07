#include "api/admision.hpp"

#include <algorithm>
#include <thread>

namespace motor::api {

Admision::Turno::Turno(Turno&& otro) noexcept : admision_(otro.admision_) {
  otro.admision_ = nullptr;
}

Admision::Turno::~Turno() {
  if (admision_ != nullptr) {
    admision_->en_curso_.fetch_sub(1, std::memory_order_release);
  }
}

Admision::Admision(std::size_t limite) : limite_(limite) {}

// Sube el contador solo si sigue por debajo del limite. Con un fetch_add y
// luego deshacer, el contador pasaria por un momento del limite y otro hilo
// seria rechazado aunque hubiera cupo.
std::optional<Admision::Turno> Admision::pedir_turno() {
  auto actual = en_curso_.load(std::memory_order_relaxed);
  do {
    if (actual >= limite_) {
      return std::nullopt;
    }
  } while (!en_curso_.compare_exchange_weak(actual, actual + 1, std::memory_order_acquire,
                                            std::memory_order_relaxed));
  return Turno(this);
}

std::size_t Admision::en_curso() const { return en_curso_.load(std::memory_order_relaxed); }

std::size_t limite_agrupar_por_defecto() {
  return std::max<std::size_t>(1, std::thread::hardware_concurrency());
}

}  // namespace motor::api
