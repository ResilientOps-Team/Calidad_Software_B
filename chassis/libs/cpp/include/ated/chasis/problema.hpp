#pragma once

#include <cstddef>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace ated::chasis {

// Problem Details para APIs HTTP (RFC 9457), con el `trace_id` del chasis.
inline constexpr std::string_view kTipoContenidoProblema = "application/problem+json";

// El contrato limita `errors` a 100 elementos.
inline constexpr std::size_t kMaxErrores = 100;

// Un error de validacion: JSON Pointer (en forma de fragmento URI) a la parte
// de la peticion que falla y su explicacion.
struct ErrorDeCampo {
  std::string puntero;
  std::string detalle;
};

// Los tres datos que todo error necesita van en el constructor; el resto es
// opcional y se asigna despues.
struct Problema {
  Problema(int estado_http, std::string detalle_caso, std::string id_traza)
      : estado(estado_http), detalle(std::move(detalle_caso)), trace_id(std::move(id_traza)) {}

  int estado;                        // `status`: el mismo codigo de la respuesta HTTP
  std::string detalle;               // `detail`: este caso concreto
  std::string trace_id;              // trace-id W3C de la peticion
  std::string tipo = "about:blank";  // `type`
  std::string titulo;                // `title`: vacio = frase estandar del codigo
  std::vector<ErrorDeCampo> errores; // `errors`: solo si hay alguno
};

// Frase estandar del codigo HTTP (RFC 9110, seccion 15; 429 de RFC 6585).
// Para un codigo sin frase conocida: "Client Error" o "Server Error".
std::string_view frase_http(int estado);

// Documento JSON de una linea. Con `titulo` vacio usa frase_http (RFC 9457,
// seccion 4.2.1). Corta `errores` a kMaxErrores y reemplaza el UTF-8
// invalido por U+FFFD en lugar de lanzar una excepcion.
std::string a_json(const Problema& problema);

}  // namespace ated::chasis
