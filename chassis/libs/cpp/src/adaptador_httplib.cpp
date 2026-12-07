#include "ated/chasis/adaptador_httplib.hpp"

#include <chrono>
#include <cstdio>
#include <stdexcept>
#include <string>
#include <utility>

namespace ated::chasis {

namespace {

using httplib::Request;
using httplib::Response;
using Resultado = httplib::Server::HandlerResponse;
using RelojMonotono = std::chrono::steady_clock;

// Claves de los datos de cada peticion en Response::user_data, que las recibe
// como const std::string&. Estaticas de funcion y no globales: si construirlas
// lanza, la excepcion se puede capturar (CERT ERR58-CPP).
const std::string& clave_traza() {
  static const std::string clave = "ated.chasis.traza";
  return clave;
}

const std::string& clave_inicio() {
  static const std::string clave = "ated.chasis.inicio";
  return clave;
}

// La traza de la peticion. Los 400 que httplib genera antes de enrutar no pasan
// por el pre-routing: para ellos se crea aqui.
const Traza& asegurar_traza(const Request& peticion, Response& respuesta,
                            const FuenteAleatoria& aleatoria) {
  if (const auto* traza = respuesta.user_data.get<Traza>(clave_traza())) {
    return *traza;
  }
  respuesta.user_data.set(clave_traza(),
                          traza_de_peticion(peticion.get_header_value("traceparent"), aleatoria));
  return *respuesta.user_data.get<Traza>(clave_traza());
}

std::string detalle(int estado, std::size_t limite_cuerpo) {
  switch (estado) {
    case 400: return "La petición HTTP no es válida.";
    case 404: return "La ruta no existe.";
    case 413:
      return "El cuerpo supera el límite de " + std::to_string(limite_cuerpo) + " bytes.";
    case 414: return "La URI es demasiado larga.";
    case 500: return "Error interno del servidor.";
    default: return "La petición terminó con el estado " + std::to_string(estado) + ".";
  }
}

Nivel nivel_para(int estado) {
  if (estado >= 500) {
    return Nivel::Error;
  }
  return estado >= 400 ? Nivel::Warn : Nivel::Info;
}

// "GET /api/v1/agrupar 200 12.3 ms": la plantilla de la ruta, no la URL, que
// puede traer datos personales.
std::string mensaje_acceso(const Request& peticion, std::string_view ruta, int estado,
                           double segundos) {
  char duracion[32];
  // Si no cabe, snprintf trunca y termina en '\0': basta para un log.
  static_cast<void>(std::snprintf(duracion, sizeof duracion, "%.1f ms", segundos * 1000));
  return peticion.method + " " + std::string(ruta) + " " + std::to_string(estado) + " " + duracion;
}

}  // namespace

void instalar(httplib::Server& servidor, PiezasChasis piezas, OpcionesHttp opciones) {
  const auto aleatoria = std::move(opciones.aleatoria);
  const auto limite = opciones.limite_cuerpo;
  auto& logger = piezas.logger;
  auto& metricas = piezas.metricas;
  const auto& disponibilidad = piezas.disponibilidad;
  const auto identidad = std::move(piezas.identidad);

  servidor.set_payload_max_length(limite);

  servidor.set_pre_routing_handler([aleatoria](const Request& peticion, Response& respuesta) {
    respuesta.user_data.set(clave_inicio(), RelojMonotono::now());
    asegurar_traza(peticion, respuesta, aleatoria);
    return Resultado::Unhandled;
  });

  servidor.Get("/health", [identidad](const Request&, Response& respuesta) {
    auto salida = salud(identidad);
    respuesta.status = salida.estado;
    respuesta.set_content(std::move(salida.cuerpo), std::string(kTipoContenidoSalud));
  });
  servidor.Get("/ready", [identidad, &disponibilidad](const Request&, Response& respuesta) {
    auto salida = preparacion(identidad, disponibilidad);
    respuesta.status = salida.estado;
    respuesta.set_content(std::move(salida.cuerpo), std::string(kTipoContenidoSalud));
  });
  // El callback se copia al lambda: no exige que PiezasChasis siga viva.
  servidor.Get("/metrics", [&metricas, extra = std::move(piezas.metricas_extra)](
                               const Request&, Response& respuesta) {
    auto texto = metricas.exponer();
    if (extra) {
      texto += extra();
    }
    respuesta.set_content(std::move(texto), std::string(kTipoContenidoMetricas));
  });

  // Corre con todo estado >= 400, tambien el que puso un handler: solo escribe
  // si el handler no dejo cuerpo.
  servidor.set_error_handler(
      [aleatoria, limite](const Request& peticion, Response& respuesta) {
        if (!respuesta.body.empty()) {
          return Resultado::Unhandled;
        }
        const auto& traza = asegurar_traza(peticion, respuesta, aleatoria);
        responder_problema(respuesta,
                           Problema(respuesta.status, detalle(respuesta.status, limite),
                                    traza.trace_id));
        return Resultado::Handled;
      });

  // Descarta lo que el handler escribio antes de fallar; el error handler pone
  // el 500. El texto de la excepcion no se registra: puede traer datos de la
  // peticion (p. ej. nlohmann incluye los ultimos bytes leidos).
  servidor.set_exception_handler(
      [&logger, aleatoria](const Request& peticion, Response& respuesta,
                           const std::exception_ptr&) {
        respuesta.status = 500;
        respuesta.body.clear();
        respuesta.headers.clear();
        const auto ruta = peticion.matched_route.empty() ? std::string(kRutaDesconocida)
                                                         : peticion.matched_route;
        logger.escribir(Nivel::Error, asegurar_traza(peticion, respuesta, aleatoria).trace_id,
                        "excepción no controlada en " + ruta);
      });

  // httplib llama al logger antes de enviar la respuesta: cuando el cliente la
  // recibe, la metrica ya esta registrada.
  servidor.set_logger([&logger, &metricas](const Request& peticion, const Response& respuesta) {
    const std::string ruta =
        peticion.matched_route.empty() ? std::string(kRutaDesconocida) : peticion.matched_route;
    const auto* inicio = respuesta.user_data.get<RelojMonotono::time_point>(clave_inicio());
    const double segundos =
        inicio ? std::chrono::duration<double>(RelojMonotono::now() - *inicio).count() : 0.0;
    metricas.registrar(ruta, respuesta.status, segundos);

    const auto nivel = nivel_para(respuesta.status);
    const auto mensaje = mensaje_acceso(peticion, ruta, respuesta.status, segundos);
    if (const auto* traza = respuesta.user_data.get<Traza>(clave_traza())) {
      logger.escribir(nivel, traza->trace_id, mensaje);
    } else {
      logger.escribir(nivel, mensaje);
    }
  });
}

std::string_view trace_id_de(const httplib::Response& respuesta) {
  const auto* traza = respuesta.user_data.get<Traza>(clave_traza());
  if (traza == nullptr) {
    throw std::logic_error("trace_id_de: el servidor no paso por ated::chasis::instalar()");
  }
  return traza->trace_id;
}

void responder_problema(httplib::Response& respuesta, const Problema& problema) {
  respuesta.status = problema.estado;
  respuesta.set_content(a_json(problema), std::string(kTipoContenidoProblema));
}

bool comprobar_salud(std::uint16_t puerto, std::chrono::milliseconds timeout) {
  // Una IP y no "localhost": sin resolver nombres (getaddrinfo) en cada chequeo.
  httplib::Client cliente("127.0.0.1", puerto);
  cliente.set_connection_timeout(timeout);
  cliente.set_read_timeout(timeout);
  cliente.set_write_timeout(timeout);
  cliente.set_max_timeout(timeout);  // tope de toda la peticion, no por operacion
  const auto respuesta = cliente.Get("/health");
  return respuesta && respuesta->status == 200;
}

}  // namespace ated::chasis
