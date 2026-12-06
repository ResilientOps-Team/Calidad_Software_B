#include <gtest/gtest.h>

#include <string>
#include <vector>

#include "application/casos.hpp"

namespace {

using motor::dominio::RegistroPersona;
namespace aplicacion = motor::aplicacion;

TEST(Casos, ElAlgoritmoDelContrato) { EXPECT_EQ(aplicacion::kAlgoritmo, "jw-ponderado-1"); }

// Ejemplo tildes-y-enie de /normalizar en api/openapi.yaml (salida real del dominio).
TEST(Casos, NormalizarLoteComoElEjemploDelContrato) {
  EXPECT_EQ(aplicacion::normalizar_lote(
                {"José", "  maría   elena ", "Núñez", "Güere", "de la Cruz", "Ñahui"}),
            (std::vector<std::string>{"JOSE", "MARIA ELENA", "NUÑEZ", "GUERE", "DE LA CRUZ", "ÑAHUI"}));
}

TEST(Casos, NormalizarLoteConservaLongitudYOrden) {
  EXPECT_EQ(aplicacion::normalizar_lote({"b", "a", "b"}), (std::vector<std::string>{"B", "A", "B"}));
}

// JW(MARTHA, MARHTA) = 0.961111 (Winkler 1990): con el paterno igual, el total
// crudo es 0.980556. Se publica con 4 decimales.
TEST(Casos, CompararRedondeaACuatroDecimales) {
  const RegistroPersona a{"A", "Martha", "Quispe", std::nullopt, std::nullopt};
  const RegistroPersona b{"B", "Marhta", "Quispe", std::nullopt, std::nullopt};
  const auto r = aplicacion::comparar(a, b);
  EXPECT_DOUBLE_EQ(r.nombres, 0.9611);
  EXPECT_DOUBLE_EQ(r.apellido_paterno, 1.0);
  EXPECT_EQ(r.apellido_materno, std::nullopt);
  EXPECT_DOUBLE_EQ(r.total, 0.9806);
}

TEST(Casos, CompararConApellidoMaterno) {
  const RegistroPersona a{"A", "Martha", "Quispe", "Mamani", std::nullopt};
  const RegistroPersona b{"B", "Marhta", "Quispe", "MAMANI", std::nullopt};
  const auto r = aplicacion::comparar(a, b);
  ASSERT_TRUE(r.apellido_materno.has_value());
  EXPECT_DOUBLE_EQ(*r.apellido_materno, 1.0);
  EXPECT_DOUBLE_EQ(r.total, 0.987);  // (0.961111 + 1 + 1) / 3 = 0.987037
}

// Contrato, esquema Par: `score` es igual al `total` de comparar para el mismo par.
TEST(Casos, ElScoreDeAgruparEsElTotalDeComparar) {
  const std::vector<RegistroPersona> lote{
      {"A", "Martha", "Quispe", std::nullopt, "1985-03-14"},
      {"B", "Marhta", "Quispe", std::nullopt, "1985-07-01"},
      {"C", "María", "Quispe", "Mamani", std::nullopt},
      {"D", "Maria", "Quispe", "Mamani", "1985-01-01"},
      {"E", "Dwayne", "Quispe", std::nullopt, std::nullopt},
      {"F", "Duane", "Quispe", std::nullopt, "1990-01-01"},
  };
  const auto resultado = aplicacion::agrupar(lote, 0.85);
  ASSERT_FALSE(resultado.pares.empty());
  for (const auto& par : resultado.pares) {
    const auto& a = lote.at(static_cast<std::size_t>(par.a[0] - 'A'));
    const auto& b = lote.at(static_cast<std::size_t>(par.b[0] - 'A'));
    EXPECT_DOUBLE_EQ(aplicacion::comparar(a, b).total, par.score) << par.a << "-" << par.b;
  }
}

TEST(Casos, AgruparRespetaElUmbral) {
  const std::vector<RegistroPersona> lote{{"A", "Martha", "Quispe", std::nullopt, std::nullopt},
                                          {"B", "Marhta", "Quispe", std::nullopt, std::nullopt}};
  EXPECT_EQ(aplicacion::agrupar(lote, 0.9806).grupos,
            (std::vector<std::vector<std::string>>{{"A", "B"}}));
  EXPECT_TRUE(aplicacion::agrupar(lote, 0.9807).pares.empty());
}

}  // namespace
