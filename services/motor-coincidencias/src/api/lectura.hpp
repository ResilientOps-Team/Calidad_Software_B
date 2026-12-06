#pragma once

#include <cstddef>
#include <string>
#include <string_view>
#include <variant>
#include <vector>

#include <nlohmann/json.hpp>

#include "ated/chasis/problema.hpp"

namespace motor::api {

// Topes estructurales del cuerpo: ninguna peticion valida se acerca (un lote de
// 10 000 registros anida 3 niveles y tiene ~60 000 valores). Acotan la memoria y
// el tiempo que cuesta leer un cuerpo hostil de hasta 16 MiB.
inline constexpr std::size_t kMaxProfundidad = 8;
inline constexpr std::size_t kMaxValores = 100000;

// Lo que se responde cuando el cuerpo no se acepta: 400, 415 o 422. La capa HTTP
// le agrega el trace_id (y, en el 422, el type y el title de problemas.md).
struct Rechazo {
  int estado = 0;
  std::string detalle;
  std::vector<ated::chasis::ErrorDeCampo> errores;  // solo en el 422
};

using Lectura = std::variant<nlohmann::json, Rechazo>;

// Lee el cuerpo de una peticion del contrato, en este orden:
//   415 si el Content-Type no es application/json;
//   400 si no es JSON (sintaxis o UTF-8 mal formado);
//   422 si supera los topes, repite una clave en un objeto (RFC 7493 §2.3) o
//       trae un numero fuera del rango de double.
// El texto de los errores de nlohmann no se copia: incluye bytes del cuerpo.
Lectura leer_cuerpo(std::string_view content_type, std::string_view cuerpo);

// 422 con "N errores en la peticion" y, como mucho, los 100 primeros errores.
Rechazo rechazo_de_validacion(std::vector<ated::chasis::ErrorDeCampo> errores);

}  // namespace motor::api
