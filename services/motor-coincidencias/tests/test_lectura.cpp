#include <gtest/gtest.h>

#include <cstddef>
#include <string>
#include <variant>
#include <vector>

#include "api/lectura.hpp"

namespace {

using ated::chasis::ErrorDeCampo;
using motor::api::kMaxProfundidad;
using motor::api::kMaxValores;
using motor::api::leer_cuerpo;
using motor::api::Lectura;
using motor::api::Rechazo;
using motor::api::rechazo_de_validacion;

constexpr const char* kJson = "application/json";
constexpr const char* kUtf8MalFormado = "El cuerpo no es JSON válido: UTF-8 mal formado.";

// El rechazo de una lectura; falla la prueba si la lectura se acepto.
Rechazo rechazo(const Lectura& lectura) {
  const auto* r = std::get_if<Rechazo>(&lectura);
  EXPECT_NE(r, nullptr) << "se esperaba un rechazo";
  return r != nullptr ? *r : Rechazo{};
}

std::vector<std::string> punteros(const Rechazo& r) {
  std::vector<std::string> salida;
  for (const auto& error : r.errores) {
    salida.push_back(error.puntero);
  }
  return salida;
}

// --- Content-Type (415) -----------------------------------------------------

TEST(LeerCuerpo, AceptaApplicationJson) {
  const auto lectura = leer_cuerpo(kJson, R"({"valores":["Ana"]})");
  ASSERT_TRUE(std::holds_alternative<nlohmann::json>(lectura));
  EXPECT_EQ(std::get<nlohmann::json>(lectura)["valores"][0], "Ana");
}

// RFC 9110 §8.3.1: tipo y subtipo no distinguen mayusculas. RFC 8259 §11:
// application/json no define charset; agregarlo no cambia nada.
TEST(LeerCuerpo, ElTipoNoDistingueMayusculasNiParametros) {
  for (const char* tipo : {"Application/JSON", "application/json; charset=utf-8",
                           "application/json;charset=UTF-8", " application/json ",
                           "application/json\t; charset=utf-8"}) {
    EXPECT_TRUE(std::holds_alternative<nlohmann::json>(leer_cuerpo(tipo, "{}"))) << tipo;
  }
}

TEST(LeerCuerpo, OtroContentTypeEs415) {
  for (const char* tipo : {"", "text/plain", "application/problem+json", "application/json-seq",
                           "application/jsonx", "application", "multipart/form-data"}) {
    const auto r = rechazo(leer_cuerpo(tipo, "{}"));
    EXPECT_EQ(r.estado, 415) << tipo;
    EXPECT_EQ(r.detalle, "El Content-Type debe ser application/json.") << tipo;
  }
}

TEST(LeerCuerpo, El415VaAntesQueElJsonInvalido) {
  EXPECT_EQ(rechazo(leer_cuerpo("text/plain", "{")).estado, 415);
}

// --- JSON invalido (400) ----------------------------------------------------

TEST(LeerCuerpo, SintaxisRotaEs400SinCopiarElCuerpo) {
  for (const char* cuerpo : {"{", "", "{\"a\":}", "[1,]", "{\"secreto\" 1}", "{\"a\":\"\\ud800\"}"}) {
    const auto r = rechazo(leer_cuerpo(kJson, cuerpo));
    EXPECT_EQ(r.estado, 400) << cuerpo;
    EXPECT_EQ(r.detalle.rfind("El cuerpo no es JSON válido", 0), 0u) << r.detalle;
    EXPECT_NE(r.detalle, kUtf8MalFormado) << cuerpo;
    EXPECT_EQ(r.detalle.find("secreto"), std::string::npos) << r.detalle;
  }
}

TEST(LeerCuerpo, Utf8MalFormadoEs400ConElDetalleDelContrato) {
  for (const char* cuerpo : {"{\"valores\":[\"\xC3\x28\"]}",     // continuacion invalida
                             "{\"valores\":[\"\xC3\"]}",         // truncado
                             "{\"valores\":[\"\xC0\xAF\"]}",     // sobrelargo
                             "{\"valores\":[\"\xED\xA0\x80\"]}"  // sustituto
       }) {
    const auto r = rechazo(leer_cuerpo(kJson, cuerpo));
    EXPECT_EQ(r.estado, 400);
    EXPECT_EQ(r.detalle, kUtf8MalFormado);
  }
}

// RFC 8259 §8.1: quien lee JSON puede ignorar el BOM.
TEST(LeerCuerpo, IgnoraElBom) {
  EXPECT_TRUE(std::holds_alternative<nlohmann::json>(leer_cuerpo(kJson, "\xEF\xBB\xBF{}")));
}

// --- Topes estructurales (422 en "#") ---------------------------------------

std::string anidado(std::size_t niveles) {
  return std::string(niveles, '[') + std::string(niveles, ']');
}

TEST(LeerCuerpo, AceptaHastaElTopeDeProfundidad) {
  EXPECT_TRUE(std::holds_alternative<nlohmann::json>(leer_cuerpo(kJson, anidado(kMaxProfundidad))));
}

TEST(LeerCuerpo, MasProfundidadEs422EnLaRaiz) {
  for (const std::size_t niveles : {kMaxProfundidad + 1, std::size_t{100000}}) {
    const auto r = rechazo(leer_cuerpo(kJson, anidado(niveles)));
    EXPECT_EQ(r.estado, 422);
    ASSERT_EQ(r.errores.size(), 1u);
    EXPECT_EQ(r.errores[0].puntero, "#");
    EXPECT_EQ(r.errores[0].detalle, "el JSON anida más de 8 niveles");
  }
}

// El arreglo cuenta como un valor: [0,0,...] con n ceros son n + 1 valores.
std::string arreglo_de_ceros(std::size_t ceros) {
  std::string json = "[0";
  for (std::size_t i = 1; i < ceros; ++i) {
    json += ",0";
  }
  return json + "]";
}

TEST(LeerCuerpo, AceptaHastaElTopeDeValores) {
  EXPECT_TRUE(std::holds_alternative<nlohmann::json>(
      leer_cuerpo(kJson, arreglo_de_ceros(kMaxValores - 1))));
}

TEST(LeerCuerpo, MasValoresEs422EnLaRaiz) {
  const auto r = rechazo(leer_cuerpo(kJson, arreglo_de_ceros(kMaxValores)));
  EXPECT_EQ(r.estado, 422);
  ASSERT_EQ(r.errores.size(), 1u);
  EXPECT_EQ(r.errores[0].puntero, "#");
  EXPECT_EQ(r.errores[0].detalle, "el JSON tiene más de 100000 valores");
}

// --- Claves repetidas (422 en la segunda) -----------------------------------

TEST(LeerCuerpo, ClaveRepetidaEs422EnLaSegunda) {
  const auto r = rechazo(leer_cuerpo(kJson, R"({"umbral":0.9,"umbral":0.95})"));
  EXPECT_EQ(r.estado, 422);
  EXPECT_EQ(r.detalle, "1 error en la petición");
  ASSERT_EQ(r.errores.size(), 1u);
  EXPECT_EQ(r.errores[0].puntero, "#/umbral");
  EXPECT_EQ(r.errores[0].detalle, "clave repetida en el objeto");
}

TEST(LeerCuerpo, ClavesRepetidasAnidadasEnOrdenDelDocumento) {
  const auto r = rechazo(leer_cuerpo(kJson, R"({"registros":[
      {"id":"a","nombres":"Ana"},
      {"id":"b","nombres":"Eva","nombres":"Eva","x":{"k":1,"k":[{"z":0,"z":0}]}}],
    "a/b":1,"a/b":2})"));
  EXPECT_EQ(r.detalle, "4 errores en la petición");
  EXPECT_EQ(punteros(r), (std::vector<std::string>{
                             "#/registros/1/nombres", "#/registros/1/x/k",
                             "#/registros/1/x/k/0/z", "#/a~1b"}));
}

// Cada tipo de valor hace avanzar el indice del arreglo que lo contiene.
TEST(LeerCuerpo, ElPunteroCuentaTodosLosTiposDeValor) {
  const auto r = rechazo(leer_cuerpo(
      kJson, R"([null,true,false,-1,1,1.5,"s",[],{},{"a":0,"a":0}])"));
  EXPECT_EQ(punteros(r), (std::vector<std::string>{"#/9/a"}));
}

TEST(LeerCuerpo, ElTopeDeValoresCuentaLosContenedores) {
  // [0,...,0,[]]: el valor que sobra es el arreglo del final.
  auto json = arreglo_de_ceros(kMaxValores - 1);
  json.insert(json.size() - 1, ",[]");
  const auto r = rechazo(leer_cuerpo(kJson, json));
  ASSERT_EQ(r.errores.size(), 1u);
  EXPECT_EQ(r.errores[0].detalle, "el JSON tiene más de 100000 valores");
}

TEST(LeerCuerpo, LaMismaClaveEnObjetosDistintosNoSeRepite) {
  EXPECT_TRUE(std::holds_alternative<nlohmann::json>(
      leer_cuerpo(kJson, R"([{"id":"a"},{"id":"b"},{"o":{"id":"c"}}])")));
}

// RFC 7493 §2.3: se comparan tras resolver los escapes.
TEST(LeerCuerpo, ClaveRepetidaConEscapes) {
  const auto r = rechazo(leer_cuerpo(kJson, R"({"ñ":1,"\u00f1":2})"));
  EXPECT_EQ(punteros(r), (std::vector<std::string>{"#/%C3%B1"}));
}

TEST(LeerCuerpo, ComoMuchoCienErroresPeroCuentaTodos) {
  std::string json = "{";
  for (int i = 0; i < 150; ++i) {
    json += "\"k" + std::to_string(i) + "\":0,\"k" + std::to_string(i) + "\":0,";
  }
  json += "\"fin\":0}";
  const auto r = rechazo(leer_cuerpo(kJson, json));
  EXPECT_EQ(r.detalle, "150 errores en la petición");
  ASSERT_EQ(r.errores.size(), 100u);
  EXPECT_EQ(r.errores.front().puntero, "#/k0");
  EXPECT_EQ(r.errores.back().puntero, "#/k99");
}

// --- Numeros fuera del rango de double (422 en el valor) --------------------

TEST(LeerCuerpo, NumeroFueraDeRangoEs422EnSuPuntero) {
  const auto r = rechazo(leer_cuerpo(kJson, R"({"umbral":0.9,"registros":[{"x":1},1e400]})"));
  EXPECT_EQ(r.estado, 422);
  ASSERT_EQ(r.errores.size(), 1u);
  EXPECT_EQ(r.errores[0].puntero, "#/registros/1");
  EXPECT_EQ(r.errores[0].detalle, "número fuera del rango representable");
  const auto en_la_raiz = rechazo(leer_cuerpo(kJson, "-1e400"));
  ASSERT_EQ(en_la_raiz.errores.size(), 1u);
  EXPECT_EQ(en_la_raiz.errores[0].puntero, "#");
}

// --- 422 de validacion ------------------------------------------------------

TEST(RechazoDeValidacion, SingularYPlural) {
  EXPECT_EQ(rechazo_de_validacion({{"#/a", "x"}}).detalle, "1 error en la petición");
  EXPECT_EQ(rechazo_de_validacion({{"#/a", "x"}, {"#/b", "y"}}).detalle, "2 errores en la petición");
}

TEST(RechazoDeValidacion, RecortaACienYConservaElOrden) {
  std::vector<ErrorDeCampo> errores;
  for (int i = 0; i < 250; ++i) {
    errores.push_back({"#/valores/" + std::to_string(i), "vacío"});
  }
  const auto r = rechazo_de_validacion(errores);
  EXPECT_EQ(r.estado, 422);
  EXPECT_EQ(r.detalle, "250 errores en la petición");
  ASSERT_EQ(r.errores.size(), 100u);
  EXPECT_EQ(r.errores.front().puntero, "#/valores/0");
  EXPECT_EQ(r.errores.back().puntero, "#/valores/99");
}

}  // namespace
