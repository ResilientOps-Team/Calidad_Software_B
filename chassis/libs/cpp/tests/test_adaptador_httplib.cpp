#include "ated/chasis/adaptador_httplib.hpp"

#include <gtest/gtest.h>

#include <nlohmann/json.hpp>

#include <chrono>
#include <cstdint>
#include <sstream>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

namespace {

using namespace ated::chasis;
using nlohmann::json;

const Identidad kIdentidad{"motor-coincidencias", "0.1.0", "centro"};
const std::string kTrace = "4bf92f3577b34da6a3ce929d0e0e4736";
const httplib::Headers kConTraza{{"traceparent", "00-" + kTrace + "-00f067aa0ba902b7-01"}};

// Campo de un cuerpo JSON, o null si el cuerpo no es un objeto con ese campo.
// No lanza: con el stub, los tests fallan por asercion.
json campo(const std::string& cuerpo, const char* nombre) {
  const auto documento = json::parse(cuerpo, nullptr, false);
  if (!documento.is_object() || !documento.contains(nombre)) {
    return nullptr;
  }
  return documento.at(nombre);
}

bool es_trace_id(const json& valor) {
  if (!valor.is_string()) {
    return false;
  }
  const auto& texto = valor.get_ref<const std::string&>();
  return texto.size() == 32 && texto.find_first_not_of("0123456789abcdef") == std::string::npos &&
         texto != std::string(32, '0');
}

// Un servidor real en 127.0.0.1 con un puerto libre, con el chasis instalado y
// tres rutas de un servicio de ejemplo.
class Adaptador : public testing::Test {
 protected:
  void arrancar(OpcionesHttp opciones = {}) {
    instalar(servidor_,
             PiezasChasis{kIdentidad, logger_, metricas_, disponibilidad_, metricas_extra_},
             std::move(opciones));
    servidor_.Post("/api/v1/eco", [](const httplib::Request& peticion, httplib::Response& respuesta) {
      respuesta.set_content(peticion.body, "text/plain");
    });
    servidor_.Post("/api/v1/invalido", [](const httplib::Request&, httplib::Response& respuesta) {
      responder_problema(respuesta,
                         Problema(422, "datos inválidos", std::string(trace_id_de(respuesta))));
    });
    servidor_.Get("/api/v1/falla", [](const httplib::Request&, httplib::Response& respuesta) {
      respuesta.set_content("respuesta a medias", "text/plain");
      throw std::runtime_error("DNI 12345678");  // dato personal: no debe ir al log
    });
    puerto_ = servidor_.bind_to_any_port("127.0.0.1");
    ASSERT_GT(puerto_, 0);
    hilo_ = std::thread([this] { servidor_.listen_after_bind(); });
    servidor_.wait_until_ready();
  }

  // Tras join() el hilo de prueba ve todo lo que escribieron los del servidor.
  void detener() {
    if (hilo_.joinable()) {
      servidor_.stop();
      hilo_.join();
    }
  }

  void TearDown() override { detener(); }

  httplib::Client cliente() const { return httplib::Client("127.0.0.1", puerto_); }

  std::vector<json> lineas_log() {
    detener();
    std::vector<json> lineas;
    std::istringstream texto(logs_.str());
    for (std::string linea; std::getline(texto, linea);) {
      lineas.push_back(json::parse(linea));
    }
    return lineas;
  }

  std::ostringstream logs_;
  Logger logger_{kIdentidad, logs_};
  Metricas metricas_{kIdentidad.servicio};
  Disponibilidad disponibilidad_;
  std::function<std::string()> metricas_extra_;  // por defecto vacio: /metrics como siempre
  httplib::Server servidor_;
  std::thread hilo_;
  int puerto_ = 0;
};

TEST_F(Adaptador, HealthYReady) {
  arrancar();
  auto cli = cliente();
  const auto health = cli.Get("/health");
  ASSERT_TRUE(health);
  EXPECT_EQ(health->status, 200);
  EXPECT_EQ(health->get_header_value("Content-Type"), "application/json");
  EXPECT_EQ(health->body, salud(kIdentidad).cuerpo);

  EXPECT_EQ(cli.Get("/ready")->status, 503);  // arrancando
  disponibilidad_.marcar_lista();
  const auto ready = cli.Get("/ready");
  EXPECT_EQ(ready->status, 200);
  EXPECT_EQ(campo(ready->body, "status"), "UP");
}

TEST_F(Adaptador, RutaInexistenteDa404ProblemJson) {
  arrancar();
  const auto respuesta = cliente().Get("/conformidad/ruta-inexistente");
  ASSERT_TRUE(respuesta);
  EXPECT_EQ(respuesta->status, 404);
  EXPECT_EQ(respuesta->get_header_value("Content-Type"), "application/problem+json");
  const auto& cuerpo = respuesta->body;
  EXPECT_EQ(campo(cuerpo, "type"), "about:blank");
  EXPECT_EQ(campo(cuerpo, "title"), "Not Found");
  EXPECT_EQ(campo(cuerpo, "status"), 404);
  EXPECT_EQ(campo(cuerpo, "detail"), "La ruta no existe.");
  EXPECT_TRUE(es_trace_id(campo(cuerpo, "trace_id"))) << cuerpo;
}

TEST_F(Adaptador, ErrorUsaLaTrazaRecibida) {
  arrancar();
  const auto respuesta = cliente().Get("/no-existe", kConTraza);
  EXPECT_EQ(campo(respuesta->body, "trace_id"), kTrace);
}

// W3C: un traceparent invalido se ignora (traza nueva), nunca se rechaza.
TEST_F(Adaptador, TraceparentInvalidoSeIgnora) {
  arrancar();
  const httplib::Headers mayusculas{{"traceparent", "00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01"}};
  const auto respuesta = cliente().Get("/no-existe", mayusculas);
  EXPECT_EQ(respuesta->status, 404);
  EXPECT_TRUE(es_trace_id(campo(respuesta->body, "trace_id"))) << respuesta->body;
}

TEST_F(Adaptador, ElProblemaDelHandlerNoSeReemplaza) {
  arrancar();
  const auto respuesta = cliente().Post("/api/v1/invalido", kConTraza, "{}", "application/json");
  EXPECT_EQ(respuesta->status, 422);
  EXPECT_EQ(respuesta->get_header_value("Content-Type"), "application/problem+json");
  EXPECT_EQ(campo(respuesta->body, "detail"), "datos inválidos");
  EXPECT_EQ(campo(respuesta->body, "trace_id"), kTrace);
}

TEST_F(Adaptador, ExcepcionDa500SinCuerpoParcialNiDatosEnElLog) {
  arrancar();
  const auto respuesta = cliente().Get("/api/v1/falla");
  EXPECT_EQ(respuesta->status, 500);
  EXPECT_EQ(respuesta->get_header_value("Content-Type"), "application/problem+json");
  EXPECT_EQ(campo(respuesta->body, "title"), "Internal Server Error");
  EXPECT_EQ(respuesta->body.find("a medias"), std::string::npos);
  const auto lineas = lineas_log();  // detiene el servidor antes de leer logs_
  ASSERT_FALSE(lineas.empty());
  EXPECT_EQ(lineas.back().at("level"), "ERROR");
  EXPECT_EQ(logs_.str().find("12345678"), std::string::npos);
}

TEST_F(Adaptador, CuerpoMayorQueElLimiteDa413) {
  OpcionesHttp opciones;
  opciones.limite_cuerpo = 16;
  arrancar(std::move(opciones));
  auto cli = cliente();
  EXPECT_EQ(cli.Post("/api/v1/eco", std::string(16, 'x'), "text/plain")->status, 200);
  const auto respuesta = cli.Post("/api/v1/eco", std::string(17, 'x'), "text/plain");
  EXPECT_EQ(respuesta->status, 413);
  EXPECT_EQ(respuesta->get_header_value("Content-Type"), "application/problem+json");
  EXPECT_EQ(campo(respuesta->body, "title"), "Content Too Large");
}

// Un metodo desconocido se rechaza antes de enrutar: tambien lleva traza.
TEST_F(Adaptador, PeticionMalFormadaDa400ConTraza) {
  arrancar();
  httplib::Request peticion;
  peticion.method = "BREW";
  peticion.path = "/health";
  const auto respuesta = cliente().send(peticion);
  ASSERT_TRUE(respuesta);
  EXPECT_EQ(respuesta->status, 400);
  EXPECT_EQ(respuesta->get_header_value("Content-Type"), "application/problem+json");
  EXPECT_TRUE(es_trace_id(campo(respuesta->body, "trace_id"))) << respuesta->body;
}

TEST_F(Adaptador, MetricasYUnaLineaDeLogPorPeticion) {
  arrancar();
  auto cli = cliente();
  cli.Get("/health");
  cli.Get("/no-existe", kConTraza);
  cli.Get("/otra/que/no-existe");
  const auto metricas = cli.Get("/metrics");
  EXPECT_EQ(metricas->get_header_value("Content-Type"), "text/plain; version=0.0.4");
  EXPECT_NE(metricas->body.find(
                R"(http_requests_total{service="motor-coincidencias",route="/health",status="200"} 1)"),
            std::string::npos)
      << metricas->body;
  EXPECT_NE(metricas->body.find(R"(route="desconocida",status="404"} 2)"), std::string::npos)
      << metricas->body;

  const auto lineas = lineas_log();
  ASSERT_EQ(lineas.size(), 4u) << logs_.str();
  EXPECT_EQ(lineas[0].at("level"), "INFO");
  EXPECT_EQ(lineas[1].at("level"), "WARN");
  EXPECT_EQ(lineas[1].at("trace_id"), kTrace);
  // La plantilla de la ruta, no la URL: la URL puede traer datos personales.
  const std::string mensaje = lineas[1].at("message");
  EXPECT_EQ(mensaje.rfind("GET desconocida 404", 0), 0u) << mensaje;
}

// SLIs propios del servicio (MOT-19): /metrics agrega el texto de
// metricas_extra despues de las metricas del chasis, en la misma respuesta.
TEST_F(Adaptador, MetricasExtraSalenTrasLasDelChasis) {
  metricas_extra_ = [] {
    return std::string("# TYPE servicio_prueba_total counter\nservicio_prueba_total 7\n");
  };
  arrancar();
  auto cli = cliente();
  cli.Get("/health");
  const auto respuesta = cli.Get("/metrics");
  ASSERT_TRUE(respuesta);
  EXPECT_EQ(respuesta->get_header_value("Content-Type"), "text/plain; version=0.0.4");
  const auto& cuerpo = respuesta->body;
  const auto chasis = cuerpo.find("http_requests_total");
  const auto extra = cuerpo.find("servicio_prueba_total 7\n");
  ASSERT_NE(chasis, std::string::npos) << cuerpo;
  ASSERT_NE(extra, std::string::npos) << cuerpo;
  EXPECT_LT(chasis, extra) << cuerpo;
}

// Varios clientes a la vez: metricas y logs compartidos. Ejecutar tambien con
// -DCHASIS_TSAN=ON.
TEST_F(Adaptador, VariosClientesALaVez) {
  arrancar();
  std::vector<std::thread> clientes;
  for (int c = 0; c < 8; ++c) {
    clientes.emplace_back([this] {
      auto cli = cliente();
      for (int i = 0; i < 25; ++i) {
        EXPECT_EQ(cli.Get("/health")->status, 200);
      }
    });
  }
  for (auto& hilo : clientes) {
    hilo.join();
  }
  EXPECT_NE(metricas_.exponer().find(R"(route="/health",status="200"} 200)"), std::string::npos);
  EXPECT_EQ(lineas_log().size(), 200u);
}

// comprobar_salud: el HEALTHCHECK de la imagen (MOT-11).
TEST_F(Adaptador, ComprobarSaludConElServicioArriba) {
  arrancar();
  EXPECT_TRUE(comprobar_salud(static_cast<std::uint16_t>(puerto_)));
}

TEST_F(Adaptador, ComprobarSaludSinNadieEscuchando) {
  arrancar();
  const auto puerto = static_cast<std::uint16_t>(puerto_);
  detener();  // el puerto queda libre: la conexion se rechaza
  EXPECT_FALSE(comprobar_salud(puerto));
}

// Un servidor sin el chasis, para respuestas que el chasis nunca da en /health.
class SaludFalsa : public testing::Test {
 protected:
  void arrancar(httplib::Server::Handler health) {
    servidor_.Get("/health", std::move(health));
    puerto_ = static_cast<std::uint16_t>(servidor_.bind_to_any_port("127.0.0.1"));
    ASSERT_GT(puerto_, 0);
    hilo_ = std::thread([this] { servidor_.listen_after_bind(); });
    servidor_.wait_until_ready();
  }

  void TearDown() override {
    if (hilo_.joinable()) {
      servidor_.stop();
      hilo_.join();
    }
  }

  httplib::Server servidor_;
  std::thread hilo_;
  std::uint16_t puerto_ = 0;
};

TEST_F(SaludFalsa, ComprobarSaludConUnEstadoDistintoDe200) {
  arrancar([](const httplib::Request&, httplib::Response& respuesta) { respuesta.status = 503; });
  EXPECT_FALSE(comprobar_salud(puerto_));
}

// Un servicio colgado no debe colgar el HEALTHCHECK: false al vencer el timeout.
TEST_F(SaludFalsa, ComprobarSaludRespetaElTimeout) {
  arrancar([](const httplib::Request&, httplib::Response& respuesta) {
    std::this_thread::sleep_for(std::chrono::seconds{1});
    respuesta.status = 200;
  });
  const auto inicio = std::chrono::steady_clock::now();
  EXPECT_FALSE(comprobar_salud(puerto_, std::chrono::milliseconds{200}));
  EXPECT_LT(std::chrono::steady_clock::now() - inicio, std::chrono::milliseconds{800});
}

TEST(AdaptadorSinInstalar, TraceIdDeFallaSinInstalar) {
  const httplib::Response respuesta;
  EXPECT_THROW(trace_id_de(respuesta), std::logic_error);
}

}  // namespace
