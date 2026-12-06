#include "api/rutas.hpp"

#include <string>
#include <utility>
#include <variant>

#include "api/conversion.hpp"
#include "api/lectura.hpp"
#include "api/validacion.hpp"
#include "application/casos.hpp"

namespace motor::api {

namespace {

using ated::chasis::Problema;
using httplib::Request;
using httplib::Response;
using nlohmann::json;

void rechazar(Response& respuesta, Rechazo rechazo) {
  Problema problema(rechazo.estado, std::move(rechazo.detalle),
                    std::string(ated::chasis::trace_id_de(respuesta)));
  if (rechazo.estado == 422) {
    problema.tipo = kTipoValidacion;
    problema.titulo = "Validación fallida";
    problema.errores = std::move(rechazo.errores);
  } else if (rechazo.estado == 415) {
    // RFC 9110 §15.5.16 y §12.5.1: el tipo que si se acepta.
    respuesta.set_header("Accept", "application/json");
  }
  ated::chasis::responder_problema(respuesta, problema);
}

// Lee, valida y, si todo esta bien, responde 200 con lo que da `procesar`.
template <typename Validar, typename Procesar>
void atender(const Request& peticion, Response& respuesta, Validar validar, Procesar procesar) {
  auto lectura = leer_cuerpo(peticion.get_header_value("Content-Type"), peticion.body);
  if (auto* rechazo = std::get_if<Rechazo>(&lectura)) {
    return rechazar(respuesta, std::move(*rechazo));
  }
  const auto& cuerpo = std::get<json>(lectura);
  if (auto errores = validar(cuerpo); !errores.empty()) {
    return rechazar(respuesta, rechazo_de_validacion(std::move(errores)));
  }
  respuesta.set_content(procesar(cuerpo).dump(), "application/json");
}

// Contrato, respuesta Sobrecarga. Retry-After en segundos (RFC 9110 §10.2.3).
void sobrecarga(Response& respuesta) {
  respuesta.set_header("Retry-After", "1");
  ated::chasis::responder_problema(
      respuesta, Problema(503, "El motor está sobrecargado. Reintente después de Retry-After.",
                          std::string(ated::chasis::trace_id_de(respuesta))));
}

// 405 sin cuerpo: el error handler del chasis lo convierte en problem+json.
void metodo_no_permitido(const Request&, Response& respuesta) {
  respuesta.status = 405;
  respuesta.set_header("Allow", "POST");  // RFC 9110 §15.5.6
}

}  // namespace

void registrar_rutas(httplib::Server& servidor, std::shared_ptr<Admision> agrupar,
                     std::shared_ptr<HistogramaLote> lote) {
  servidor.Post("/api/v1/normalizar", [](const Request& peticion, Response& respuesta) {
    atender(peticion, respuesta, validar_normalizar, [](const json& cuerpo) {
      return respuesta_normalizar(aplicacion::normalizar_lote(valores_de(cuerpo)));
    });
  });
  servidor.Post("/api/v1/comparar", [](const Request& peticion, Response& respuesta) {
    atender(peticion, respuesta, validar_comparar, [](const json& cuerpo) {
      return respuesta_comparar(
          aplicacion::comparar(registro_de(cuerpo.at("a")), registro_de(cuerpo.at("b"))));
    });
  });
  // El turno se pide antes de analizar el cuerpo y se mantiene hasta responder.
  servidor.Post("/api/v1/agrupar", [agrupar, lote](const Request& peticion, Response& respuesta) {
    const auto turno = agrupar->pedir_turno();
    if (!turno) {
      return sobrecarga(respuesta);
    }
    atender(peticion, respuesta, validar_agrupar, [lote](const json& cuerpo) {
      auto cuerpo_respuesta = respuesta_agrupar(
          aplicacion::agrupar(registros_de(cuerpo), cuerpo.at("umbral").get<double>()));
      // Se observa con la respuesta ya calculada: un lote que falle (500) no
      // entra al SLI.
      if (lote != nullptr) {
        lote->observar(cuerpo.at("registros").size());
      }
      return cuerpo_respuesta;
    });
  });

  // HEAD se atiende con los handlers de GET.
  for (const char* ruta : {"/api/v1/normalizar", "/api/v1/comparar", "/api/v1/agrupar"}) {
    servidor.Get(ruta, metodo_no_permitido);
    servidor.Put(ruta, metodo_no_permitido);
    servidor.Patch(ruta, metodo_no_permitido);
    servidor.Delete(ruta, metodo_no_permitido);
    servidor.Options(ruta, metodo_no_permitido);
  }
}

}  // namespace motor::api
