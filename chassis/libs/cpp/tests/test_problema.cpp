#include "ated/chasis/problema.hpp"

#include <gtest/gtest.h>
#include <nlohmann/json.hpp>

#include <string>
#include <string_view>
#include <utility>

namespace {

using ated::chasis::a_json;
using ated::chasis::ErrorDeCampo;
using ated::chasis::frase_http;
using ated::chasis::Problema;
using json = nlohmann::json;

constexpr const char* kTraza = "4bf92f3577b34da6a3ce929d0e0e4736";

// Lee el documento sin lanzar excepciones: un JSON invalido falla por asercion.
json leer(const std::string& texto) {
  auto documento = json::parse(texto, nullptr, /*allow_exceptions=*/false);
  EXPECT_FALSE(documento.is_discarded()) << "no es JSON: " << texto;
  return documento;
}

// Lo que comprueba la prueba de conformidad del chasis (PLT-11) en un 404.
TEST(Problema, IncluyeLosCincoCamposConStatusNumerico) {
  const auto documento = leer(a_json({404, "La ruta no existe.", kTraza}));
  EXPECT_EQ(documento.value("type", ""), "about:blank");
  EXPECT_EQ(documento.value("title", ""), "Not Found");
  ASSERT_TRUE(documento.contains("status"));
  EXPECT_TRUE(documento["status"].is_number_integer());
  EXPECT_EQ(documento.value("status", 0), 404);
  EXPECT_EQ(documento.value("detail", ""), "La ruta no existe.");
  EXPECT_EQ(documento.value("trace_id", ""), kTraza);
}

TEST(Problema, EsUnaSolaLinea) {
  const auto texto = a_json({500, "linea uno\nlinea dos", kTraza});
  EXPECT_EQ(texto.find('\n'), std::string::npos) << texto;
}

TEST(Problema, TipoDeContenidoDeRfc9457) {
  EXPECT_EQ(ated::chasis::kTipoContenidoProblema, "application/problem+json");
}

// RFC 9110, seccion 15: nombres actuales (413 y 422 cambiaron respecto de RFC 7231).
TEST(FraseHttp, UsaLosNombresDeRfc9110) {
  EXPECT_EQ(frase_http(400), "Bad Request");
  EXPECT_EQ(frase_http(404), "Not Found");
  EXPECT_EQ(frase_http(413), "Content Too Large");
  EXPECT_EQ(frase_http(415), "Unsupported Media Type");
  EXPECT_EQ(frase_http(422), "Unprocessable Content");
  EXPECT_EQ(frase_http(429), "Too Many Requests");
  EXPECT_EQ(frase_http(500), "Internal Server Error");
  EXPECT_EQ(frase_http(503), "Service Unavailable");
  EXPECT_EQ(frase_http(504), "Gateway Timeout");
}

// Lista de RFC 9110 (titulos de las secciones 15.5.x y 15.6.x, sin 418 "Unused")
// y 429 de RFC 6585.
TEST(FraseHttp, CoincidenTodasConLaListaPublicada) {
  const std::pair<int, std::string_view> publicadas[] = {
      {400, "Bad Request"}, {401, "Unauthorized"}, {402, "Payment Required"},
      {403, "Forbidden"}, {404, "Not Found"}, {405, "Method Not Allowed"},
      {406, "Not Acceptable"}, {407, "Proxy Authentication Required"},
      {408, "Request Timeout"}, {409, "Conflict"}, {410, "Gone"}, {411, "Length Required"},
      {412, "Precondition Failed"}, {413, "Content Too Large"}, {414, "URI Too Long"},
      {415, "Unsupported Media Type"}, {416, "Range Not Satisfiable"},
      {417, "Expectation Failed"}, {421, "Misdirected Request"},
      {422, "Unprocessable Content"}, {426, "Upgrade Required"}, {429, "Too Many Requests"},
      {500, "Internal Server Error"}, {501, "Not Implemented"}, {502, "Bad Gateway"},
      {503, "Service Unavailable"}, {504, "Gateway Timeout"},
      {505, "HTTP Version Not Supported"}};
  for (const auto& [codigo, frase] : publicadas) {
    EXPECT_EQ(frase_http(codigo), frase) << "codigo " << codigo;
  }
}

TEST(FraseHttp, CodigoDesconocidoUsaSuClase) {
  EXPECT_EQ(frase_http(499), "Client Error");
  EXPECT_EQ(frase_http(599), "Server Error");
}

TEST(Problema, TituloVacioUsaLaFraseDelCodigo) {
  const auto documento = leer(a_json({413, "Supera 16 MiB.", kTraza}));
  EXPECT_EQ(documento.value("title", ""), "Content Too Large");
}

TEST(Problema, TipoPropioConservaSuTituloEnUtf8) {
  Problema problema{422, "El lote tiene 1 error.", kTraza};
  problema.tipo = "https://example.org/problemas.md#validacion";
  problema.titulo = "Validación fallida";
  const auto texto = a_json(problema);
  EXPECT_NE(texto.find("Validación fallida"), std::string::npos) << texto;
  const auto documento = leer(texto);
  EXPECT_EQ(documento.value("type", ""), problema.tipo);
  EXPECT_EQ(documento.value("title", ""), "Validación fallida");
}

TEST(Problema, SinErroresNoIncluyeElMiembro) {
  EXPECT_FALSE(leer(a_json({400, "No es JSON.", kTraza})).contains("errors"));
}

TEST(Problema, IncluyeLosErroresConPointerYDetail) {
  Problema problema{422, "El lote tiene 1 error.", kTraza};
  problema.errores.push_back({"#/registros/3/id", "Id repetido."});
  const auto errores = leer(a_json(problema)).value("errors", json::array());
  ASSERT_EQ(errores.size(), 1U);
  EXPECT_EQ(errores[0].value("pointer", ""), "#/registros/3/id");
  EXPECT_EQ(errores[0].value("detail", ""), "Id repetido.");
}

TEST(Problema, LimitaLosErroresA100) {
  Problema problema{422, "Muchos errores.", kTraza};
  for (int i = 0; i < 150; ++i) {
    problema.errores.push_back({"#/registros/" + std::to_string(i), "Falta id."});
  }
  const auto errores = leer(a_json(problema)).value("errors", json::array());
  ASSERT_EQ(errores.size(), 100U);
  EXPECT_EQ(errores[99].value("pointer", ""), "#/registros/99");
}

TEST(Problema, EscapaComillasBarrasYControles) {
  const std::string detalle = "dijo \"hola\"\\ y\ttab";
  EXPECT_EQ(leer(a_json({400, detalle, kTraza})).value("detail", ""), detalle);
}

// El detalle puede repetir texto del cliente; nlohmann lanzaria type_error.316.
TEST(Problema, ReemplazaElUtf8InvalidoSinLanzar) {
  std::string texto;
  ASSERT_NO_THROW(texto = a_json({400, "byte suelto \xC3( aqui", kTraza}));
  EXPECT_EQ(leer(texto).value("detail", ""), "byte suelto \xEF\xBF\xBD( aqui");
}

}  // namespace
