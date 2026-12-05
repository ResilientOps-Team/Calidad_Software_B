#include "ated/chasis/problema.hpp"

#include <algorithm>

#include <nlohmann/json.hpp>

namespace ated::chasis {

std::string_view frase_http(int estado) {
  switch (estado) {
    // RFC 9110, seccion 15.5.
    case 400: return "Bad Request";
    case 401: return "Unauthorized";
    case 402: return "Payment Required";
    case 403: return "Forbidden";
    case 404: return "Not Found";
    case 405: return "Method Not Allowed";
    case 406: return "Not Acceptable";
    case 407: return "Proxy Authentication Required";
    case 408: return "Request Timeout";
    case 409: return "Conflict";
    case 410: return "Gone";
    case 411: return "Length Required";
    case 412: return "Precondition Failed";
    case 413: return "Content Too Large";
    case 414: return "URI Too Long";
    case 415: return "Unsupported Media Type";
    case 416: return "Range Not Satisfiable";
    case 417: return "Expectation Failed";
    case 421: return "Misdirected Request";
    case 422: return "Unprocessable Content";
    case 426: return "Upgrade Required";
    // RFC 6585, seccion 4.
    case 429: return "Too Many Requests";
    // RFC 9110, seccion 15.6.
    case 500: return "Internal Server Error";
    case 501: return "Not Implemented";
    case 502: return "Bad Gateway";
    case 503: return "Service Unavailable";
    case 504: return "Gateway Timeout";
    case 505: return "HTTP Version Not Supported";
    default: return estado >= 500 ? "Server Error" : "Client Error";
  }
}

std::string a_json(const Problema& problema) {
  // ordered_json conserva el orden de los miembros de RFC 9457.
  nlohmann::ordered_json documento;
  documento["type"] = problema.tipo;
  documento["title"] = problema.titulo.empty() ? std::string(frase_http(problema.estado))
                                               : problema.titulo;
  documento["status"] = problema.estado;
  documento["detail"] = problema.detalle;
  documento["trace_id"] = problema.trace_id;

  if (!problema.errores.empty()) {
    auto errores = nlohmann::ordered_json::array();
    const auto cuantos = std::min(problema.errores.size(), kMaxErrores);
    for (std::size_t i = 0; i < cuantos; ++i) {
      errores.push_back({{"pointer", problema.errores[i].puntero},
                         {"detail", problema.errores[i].detalle}});
    }
    documento["errors"] = std::move(errores);
  }

  // Una linea, UTF-8 sin escapar y U+FFFD en lugar de una excepcion si el
  // texto trae UTF-8 invalido (por defecto nlohmann lanza type_error.316).
  return documento.dump(-1, ' ', false, nlohmann::ordered_json::error_handler_t::replace);
}

}  // namespace ated::chasis
