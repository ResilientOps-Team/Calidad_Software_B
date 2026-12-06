// Pruebas de integracion: servidor HTTP real (chasis + rutas del motor) en un
// puerto efimero y cliente cpp-httplib.

#include <gtest/gtest.h>

#include <algorithm>
#include <memory>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

#include <nlohmann/json.hpp>

#include "api/rutas.hpp"

namespace {

using json = nlohmann::json;

constexpr const char* kJson = "application/json";

// Sin std::regex: con GCC 12 y sanitizers da un falso -Wmaybe-uninitialized.
bool es_hex32(const std::string& id) {
  const auto hex = [](char c) { return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'); };
  return id.size() == 32 && std::all_of(id.begin(), id.end(), hex);
}

class Rutas : public ::testing::Test {
 protected:
  void SetUp() override {
    // El mismo histograma observa en las rutas y se expone en /metrics, como
    // lo cablea main.cpp.
    ated::chasis::instalar(servidor_, {identidad_, logger_, metricas_, disponibilidad_,
                                       [sli = sli_] { return sli->exponer(); }});
    motor::api::registrar_rutas(servidor_, admision_, sli_);
    puerto_ = servidor_.bind_to_any_port("127.0.0.1");
    ASSERT_GT(puerto_, 0);
    hilo_ = std::thread([this] { servidor_.listen_after_bind(); });
    servidor_.wait_until_ready();
  }

  void TearDown() override {
    servidor_.stop();
    if (hilo_.joinable()) {
      hilo_.join();
    }
  }

  httplib::Client cliente() const { return httplib::Client("127.0.0.1", puerto_); }

  httplib::Result post(const std::string& ruta, const std::string& cuerpo,
                       const std::string& tipo = kJson, const httplib::Headers& cabeceras = {}) {
    return cliente().Post(ruta, cabeceras, cuerpo, tipo);
  }

  // Comprueba un problem+json (RFC 9457) con el estado dado y lo devuelve
  // (un objeto vacio si la respuesta no lo es).
  static json problema(const httplib::Result& r, int estado) {
    EXPECT_TRUE(r);
    if (!r) {
      return json::object();
    }
    EXPECT_EQ(r->status, estado);
    EXPECT_EQ(r->get_header_value("Content-Type"), "application/problem+json");
    const auto cuerpo = json::parse(r->body, nullptr, false);
    if (!cuerpo.is_object()) {
      ADD_FAILURE() << "no es un objeto JSON: " << r->body;
      return json::object();
    }
    EXPECT_EQ(cuerpo.value("status", 0), estado);
    EXPECT_TRUE(es_hex32(cuerpo.value("trace_id", "")));
    return cuerpo;
  }

  ated::chasis::Identidad identidad_{"motor-coincidencias", "0.1.0", "prueba"};
  std::ostringstream logs_;
  ated::chasis::Logger logger_{identidad_, logs_};
  ated::chasis::Metricas metricas_{"motor-coincidencias"};
  ated::chasis::Disponibilidad disponibilidad_;
  // Un solo cupo de /agrupar: las pruebas lo ocupan para provocar el 503.
  std::shared_ptr<motor::api::Admision> admision_ = std::make_shared<motor::api::Admision>(1);
  std::shared_ptr<motor::api::HistogramaLote> sli_ =
      std::make_shared<motor::api::HistogramaLote>("motor-coincidencias");
  httplib::Server servidor_;
  int puerto_ = 0;
  std::thread hilo_;
};

// --- 200 ----------------------------------------------------------------------

TEST_F(Rutas, NormalizarComoElEjemploDelContrato) {
  const auto r = post("/api/v1/normalizar",
                      R"({"valores":["José","  maría   elena ","Núñez","Güere","de la Cruz","Ñahui"]})");
  ASSERT_TRUE(r);
  EXPECT_EQ(r->status, 200);
  EXPECT_EQ(r->get_header_value("Content-Type"), kJson);
  EXPECT_EQ(json::parse(r->body),
            json::parse(R"({"normalizados":["JOSE","MARIA ELENA","NUÑEZ","GUERE","DE LA CRUZ","ÑAHUI"]})"));
}

TEST_F(Rutas, Comparar) {
  const auto r = post("/api/v1/comparar", R"({
      "a":{"id":"A","nombres":"Martha","apellido_paterno":"Quispe"},
      "b":{"id":"B","nombres":"Marhta","apellido_paterno":"Quispe","apellido_materno":null}})");
  ASSERT_TRUE(r);
  EXPECT_EQ(r->status, 200);
  EXPECT_EQ(r->get_header_value("Content-Type"), kJson);
  EXPECT_EQ(json::parse(r->body),
            json::parse(R"({"total":0.9806,"campos":{"nombres":0.9611,"apellido_paterno":1.0,"apellido_materno":null},"algoritmo":"jw-ponderado-1"})"));
}

TEST_F(Rutas, Agrupar) {
  const auto r = post("/api/v1/agrupar", R"({"umbral":0.95,"registros":[
      {"id":"B","nombres":"Marhta","apellido_paterno":"Quispe","fecha_nacimiento":"1985-03-14"},
      {"id":"A","nombres":"Martha","apellido_paterno":"Quispe","fecha_nacimiento":"1985-07-01"},
      {"id":"C","nombres":"Dwayne","apellido_paterno":"Paz"}]})");
  ASSERT_TRUE(r);
  EXPECT_EQ(r->status, 200);
  EXPECT_EQ(json::parse(r->body),
            json::parse(R"({"grupos":[["A","B"]],"pares":[{"a":"A","b":"B","score":0.9806}],"algoritmo":"jw-ponderado-1"})"));
}

// SLI de MOT-19: /metrics expone el histograma del tamaño de lote y solo los
// /agrupar con 200 lo alimentan (ni los 422 ni las otras rutas).
TEST_F(Rutas, MetricsExponeElTamanoDelLoteDeAgrupar) {
  const auto r = post("/api/v1/agrupar", R"({"umbral":0.95,"registros":[
      {"id":"A","nombres":"Martha","apellido_paterno":"Quispe"},
      {"id":"B","nombres":"Marhta","apellido_paterno":"Quispe"},
      {"id":"C","nombres":"Dwayne","apellido_paterno":"Paz"}]})");
  ASSERT_TRUE(r);
  ASSERT_EQ(r->status, 200);
  problema(post("/api/v1/agrupar", R"({"registros":[],"umbral":0.5})"), 422);
  const auto normalizar = post("/api/v1/normalizar", R"({"valores":["A"]})");
  ASSERT_TRUE(normalizar);
  ASSERT_EQ(normalizar->status, 200);

  const auto metrics = cliente().Get("/metrics");
  ASSERT_TRUE(metrics);
  const auto& cuerpo = metrics->body;
  const auto chasis = cuerpo.find("http_requests_total");
  const auto cuenta = cuerpo.find(
      "motor_agrupar_lote_registros_count{service=\"motor-coincidencias\"} 1\n");
  EXPECT_NE(chasis, std::string::npos) << cuerpo;
  ASSERT_NE(cuenta, std::string::npos) << cuerpo;
  EXPECT_LT(chasis, cuenta) << cuerpo;  // tras las metricas del chasis
  EXPECT_NE(cuerpo.find(
                "motor_agrupar_lote_registros_bucket{service=\"motor-coincidencias\",le=\"10\"} 1\n"),
            std::string::npos)
      << cuerpo;  // el lote de 3 cae en le="10"
}

// --- Errores del cuerpo -------------------------------------------------------

TEST_F(Rutas, ContentTypeIncorrectoEs415ConAccept) {
  const auto r = post("/api/v1/normalizar", R"({"valores":["A"]})", "text/plain");
  const auto p = problema(r, 415);
  EXPECT_EQ(p.value("type", ""), "about:blank");
  EXPECT_EQ(p.value("title", ""), "Unsupported Media Type");
  ASSERT_TRUE(r);
  EXPECT_EQ(r->get_header_value("Accept"), kJson);  // RFC 9110 §15.5.16 y §12.5.1
}

TEST_F(Rutas, JsonInvalidoEs400) {
  const auto p = problema(post("/api/v1/comparar", "{\"a\":"), 400);
  EXPECT_EQ(p.value("title", ""), "Bad Request");
  EXPECT_EQ(problema(post("/api/v1/agrupar", "{\"x\":\"\xC3\x28\"}"), 400).value("detail", ""),
            "El cuerpo no es JSON válido: UTF-8 mal formado.");
}

TEST_F(Rutas, ValidacionEs422ConElTipoDelContrato) {
  const auto p = problema(post("/api/v1/agrupar", R"({"registros":[],"umbral":0.5})"), 422);
  EXPECT_EQ(p.value("type", ""), motor::api::kTipoValidacion);
  EXPECT_EQ(p.value("title", ""), "Validación fallida");
  EXPECT_EQ(p.value("detail", ""), "1 error en la petición");
  EXPECT_EQ(p.value("errors", json()),
            json::parse(R"([{"pointer":"#/umbral","detail":"debe estar entre 0.85 y 1"}])"));
}

// Los 422 de la lectura (clave repetida, topes) llevan el mismo tipo.
TEST_F(Rutas, ClaveRepetidaEs422ConElTipoDelContrato) {
  const auto p = problema(post("/api/v1/normalizar", R"({"valores":["A"],"valores":["B"]})"), 422);
  EXPECT_EQ(p.value("type", ""), motor::api::kTipoValidacion);
  EXPECT_EQ(p.value("errors", json()),
            json::parse(R"([{"pointer":"#/valores","detail":"clave repetida en el objeto"}])"));
}

TEST_F(Rutas, ElTraceIdDelErrorEsElDelTraceparent) {
  const httplib::Headers cabeceras{
      {"traceparent", "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"}};
  const auto p = problema(post("/api/v1/normalizar", "{}", kJson, cabeceras), 422);
  EXPECT_EQ(p.value("trace_id", ""), "4bf92f3577b34da6a3ce929d0e0e4736");
}

// --- Sobrecarga (503) ---------------------------------------------------------

// Contrato, respuesta Sobrecarga: sin cupo, /agrupar responde 503 con
// Retry-After antes de analizar el cuerpo, y las demas rutas no se limitan.
TEST_F(Rutas, AgruparSinCupoEs503ConRetryAfter) {
  const std::string agrupar = R"({"umbral":0.9,"registros":[{"id":"A","nombres":"Ana","apellido_paterno":"Paz"}]})";
  auto turno = admision_->pedir_turno();
  ASSERT_TRUE(turno.has_value());

  const auto r = post("/api/v1/agrupar", agrupar);
  const auto p = problema(r, 503);
  EXPECT_EQ(p.value("title", ""), "Service Unavailable");
  EXPECT_EQ(p.value("detail", ""), "El motor está sobrecargado. Reintente después de Retry-After.");
  ASSERT_TRUE(r);
  EXPECT_EQ(r->get_header_value("Retry-After"), "1");

  problema(post("/api/v1/agrupar", "{roto"), 503);  // no llega a analizar el cuerpo
  const auto normalizar = post("/api/v1/normalizar", R"({"valores":["A"]})");
  ASSERT_TRUE(normalizar);
  EXPECT_EQ(normalizar->status, 200);

  turno.reset();
  const auto despues = post("/api/v1/agrupar", agrupar);
  ASSERT_TRUE(despues);
  EXPECT_EQ(despues->status, 200);
  EXPECT_EQ(admision_->en_curso(), 0u);
}

// --- Metodos y rutas ----------------------------------------------------------

// RFC 9110 §15.5.6: un 405 debe llevar `Allow`.
TEST_F(Rutas, OtrosMetodosSon405ConAllow) {
  auto c = cliente();
  for (const auto* ruta : {"/api/v1/normalizar", "/api/v1/comparar", "/api/v1/agrupar"}) {
    std::vector<httplib::Result> respuestas;
    respuestas.push_back(c.Get(ruta));
    respuestas.push_back(c.Put(ruta, "{}", kJson));
    respuestas.push_back(c.Patch(ruta, "{}", kJson));
    respuestas.push_back(c.Delete(ruta));
    respuestas.push_back(c.Options(ruta));
    for (const auto& r : respuestas) {
      problema(r, 405);
      ASSERT_TRUE(r);
      EXPECT_EQ(r->get_header_value("Allow"), "POST") << ruta;
    }
    const auto cabeza = c.Head(ruta);
    ASSERT_TRUE(cabeza);
    EXPECT_EQ(cabeza->status, 405);
    EXPECT_EQ(cabeza->get_header_value("Allow"), "POST");
  }
}

TEST_F(Rutas, RutaDesconocidaSigueSiendo404) {
  problema(post("/api/v1/otra", "{}"), 404);
}

TEST_F(Rutas, LasMetricasUsanLaPlantillaDeLaRuta) {
  ASSERT_TRUE(post("/api/v1/normalizar", R"({"valores":["A"]})"));
  const auto r = cliente().Get("/metrics");
  ASSERT_TRUE(r);
  EXPECT_NE(r->body.find(R"(route="/api/v1/normalizar",status="200")"), std::string::npos);
}

}  // namespace
