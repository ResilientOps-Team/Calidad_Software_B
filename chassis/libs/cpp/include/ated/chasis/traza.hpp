#pragma once

#include <cstddef>
#include <cstdint>
#include <functional>
#include <optional>
#include <string>
#include <string_view>

namespace ated::chasis {

// Contexto de traza de W3C Trace Context Level 1
// (https://www.w3.org/TR/trace-context/).
struct Traza {
  std::string trace_id;    // 32 hex en minuscula, no todo ceros
  std::string parent_id;   // 16 hex en minuscula; vacio si la traza es nueva
  std::uint8_t flags = 0;  // trace-flags; el bit 0 es "sampled"
};

// Parsea la cabecera `traceparent`. Devuelve nullopt si no es valida: la
// cabecera invalida se ignora y se inicia una traza nueva, nunca se rechaza
// la peticion (W3C Trace Context, secciones 3.2.2.3, 3.2.4 y 4.3).
std::optional<Traza> parsear_traceparent(std::string_view cabecera);

// Fuente de 64 bits aleatorios. Se inyecta para que las pruebas sean
// deterministas; en produccion se usa fuente_aleatoria_del_sistema().
using FuenteAleatoria = std::function<std::uint64_t()>;

// Generador por hilo (std::mt19937_64 sembrado con std::random_device):
// se puede usar desde varios hilos a la vez.
FuenteAleatoria fuente_aleatoria_del_sistema();

// Intentos de nuevo_trace_id antes de rendirse con una fuente que solo da
// ceros (con la del sistema, la probabilidad de un intento en cero es 2^-128).
inline constexpr std::size_t kIntentosTraceId = 8;

// trace-id nuevo: 32 hex en minuscula, nunca todo ceros (seccion 3.2.2.3).
// Tambien sirve para los logs que no vienen de una peticion. Si la fuente da
// ceros kIntentosTraceId veces seguidas, devuelve 000...01: siempre termina.
std::string nuevo_trace_id(const FuenteAleatoria& azar);

// Traza de una peticion entrante: la de `traceparent` si es valida; si falta
// (cadena vacia) o es invalida, una traza nueva sin parent-id.
Traza traza_de_peticion(std::string_view traceparent, const FuenteAleatoria& azar);

}  // namespace ated::chasis
