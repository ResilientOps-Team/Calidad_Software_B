#pragma once

#include <atomic>
#include <cstddef>
#include <optional>

namespace motor::api {

// Control de admision: deja pasar a lo sumo `limite` peticiones a la vez. La
// que no consigue turno debe responder 503 con Retry-After (contrato,
// respuesta Sobrecarga): si la cola de cpp-httplib se llena, httplib cierra el
// socket sin responder. Seguro entre hilos.
class Admision {
 public:
  // Turno concedido; lo devuelve al destruirse. Solo se mueve.
  class Turno {
   public:
    Turno(Turno&& otro) noexcept;
    Turno& operator=(Turno&&) = delete;
    Turno(const Turno&) = delete;
    Turno& operator=(const Turno&) = delete;
    ~Turno();

   private:
    friend class Admision;
    explicit Turno(Admision* admision) : admision_(admision) {}
    Admision* admision_;
  };

  explicit Admision(std::size_t limite);

  // Un turno si hay cupo; nullopt si ya hay `limite` en curso.
  std::optional<Turno> pedir_turno();

  std::size_t limite() const { return limite_; }
  std::size_t en_curso() const;

 private:
  std::size_t limite_;
  std::atomic<std::size_t> en_curso_{0};
};

// Limite de /agrupar simultaneos: hardware_concurrency(), al menos 1 (puede
// devolver 0 si no lo sabe). Se ajusta con la carga de MOT-17.
std::size_t limite_agrupar_por_defecto();

}  // namespace motor::api
