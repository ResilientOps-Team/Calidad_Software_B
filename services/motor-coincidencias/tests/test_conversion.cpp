#include <gtest/gtest.h>

#include <string>
#include <vector>

#include "api/conversion.hpp"

namespace {

using json = nlohmann::json;
using motor::dominio::RegistroPersona;
namespace api = motor::api;

TEST(Conversion, ValoresDeNormalizar) {
  EXPECT_EQ(api::valores_de(json::parse(R"({"valores":["Ana","  b "]})")),
            (std::vector<std::string>{"Ana", "  b "}));
}

TEST(Conversion, RegistroCompleto) {
  const auto r = api::registro_de(json::parse(
      R"({"id":"R1","nombres":"José","apellido_paterno":"Núñez","apellido_materno":"Quispe","fecha_nacimiento":"1985-03-14"})"));
  EXPECT_EQ(r.id, "R1");
  EXPECT_EQ(r.nombres, "José");
  EXPECT_EQ(r.apellido_paterno, "Núñez");
  EXPECT_EQ(r.apellido_materno, "Quispe");
  EXPECT_EQ(r.fecha_nacimiento, "1985-03-14");
}

// Contrato: ausente y null significan lo mismo.
TEST(Conversion, OpcionalesAusentesONull) {
  for (const char* cuerpo : {R"({"id":"R1","nombres":"A","apellido_paterno":"B"})",
                             R"({"id":"R1","nombres":"A","apellido_paterno":"B","apellido_materno":null,"fecha_nacimiento":null})"}) {
    const auto r = api::registro_de(json::parse(cuerpo));
    EXPECT_EQ(r.id, "R1") << cuerpo;
    EXPECT_EQ(r.apellido_materno, std::nullopt) << cuerpo;
    EXPECT_EQ(r.fecha_nacimiento, std::nullopt) << cuerpo;
  }
}

TEST(Conversion, RegistrosDeAgruparEnOrden) {
  const auto registros = api::registros_de(json::parse(
      R"({"umbral":0.9,"registros":[{"id":"B","nombres":"x","apellido_paterno":"y"},{"id":"A","nombres":"x","apellido_paterno":"y"}]})"));
  ASSERT_EQ(registros.size(), 2u);
  EXPECT_EQ(registros[0].id, "B");
  EXPECT_EQ(registros[1].id, "A");
}

TEST(Conversion, RespuestaNormalizar) {
  EXPECT_EQ(api::respuesta_normalizar({"JOSE", "ÑAHUI"}),
            json::parse(R"({"normalizados":["JOSE","ÑAHUI"]})"));
}

TEST(Conversion, RespuestaCompararConMaternoNull) {
  EXPECT_EQ(api::respuesta_comparar({0.9806, 0.9611, 1.0, std::nullopt}),
            json::parse(R"({"total":0.9806,"campos":{"nombres":0.9611,"apellido_paterno":1.0,"apellido_materno":null},"algoritmo":"jw-ponderado-1"})"));
  EXPECT_EQ(api::respuesta_comparar({0.987, 0.9611, 1.0, 1.0})["campos"]["apellido_materno"], 1.0);
}

TEST(Conversion, RespuestaAgrupar) {
  const motor::dominio::ResultadoAgrupacion agrupacion{{{"A", "B", "C"}}, {{"A", "B", 0.95}, {"B", "C", 0.9}}};
  EXPECT_EQ(api::respuesta_agrupar(agrupacion),
            json::parse(R"({"grupos":[["A","B","C"]],"pares":[{"a":"A","b":"B","score":0.95},{"a":"B","b":"C","score":0.9}],"algoritmo":"jw-ponderado-1"})"));
}

TEST(Conversion, RespuestaAgruparVacia) {
  EXPECT_EQ(api::respuesta_agrupar({}),
            json::parse(R"({"grupos":[],"pares":[],"algoritmo":"jw-ponderado-1"})"));
}

// Los scores salen como numeros cortos: 0.9806, no 0.98060000000000003.
TEST(Conversion, LosScoresSeSerializanCortos) {
  EXPECT_EQ(api::respuesta_comparar({0.9806, 0.9611, 1.0, std::nullopt}).dump(),
            R"({"algoritmo":"jw-ponderado-1","campos":{"apellido_materno":null,"apellido_paterno":1.0,"nombres":0.9611},"total":0.9806})");
}

}  // namespace
