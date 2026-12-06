#pragma once

#include <atomic>
#include <string>
#include <string_view>

#include "ated/chasis/log.hpp"

namespace ated::chasis {

// /health y /ready (chassis/cross-cutting/health-check/ESTANDAR.md). Cuerpo:
// {"status":"UP"|"DOWN","service":...,"version":...,"node":...}
inline constexpr std::string_view kTipoContenidoSalud = "application/json";

struct RespuestaSalud {
  int estado;
  std::string cuerpo;
};

// Si el servicio acepta peticiones. Empieza en "no listo": /ready responde 503
// mientras el servicio arranca y otra vez al apagarse (SIGTERM). Se consulta
// desde los hilos del servidor, por eso es atomico.
class Disponibilidad {
 public:
  void marcar_lista() noexcept;
  void marcar_no_lista() noexcept;
  bool lista() const noexcept;

 private:
  std::atomic<bool> lista_{false};
};

// GET /health (liveness): 200 y "UP" mientras el proceso responda. No consulta
// dependencias.
RespuestaSalud salud(const Identidad& identidad);

// GET /ready (readiness): 200 y "UP" si esta lista; si no, 503 y "DOWN".
RespuestaSalud preparacion(const Identidad& identidad, const Disponibilidad& disponibilidad);

}  // namespace ated::chasis
