#include "domain/agrupador.hpp"

#include <gtest/gtest.h>

#include <string>
#include <vector>

namespace {

using motor::dominio::agrupar;
using motor::dominio::RegistroPersona;

constexpr double kTolerancia = 1e-4;

// Lote del ejemplo "lote-con-duplicados" del contrato (api/openapi.yaml).
std::vector<RegistroPersona> lote_del_contrato() {
  return {
      {"MINSA-000123", "José", "Núñez", "Quispe", "1985-03-14"},
      {"MINAGRI-004571", "JOSE", "NUNEZ", "QUISPE", "1985-03-14"},
      {"PRODUCE-000077", "José", "Nuñes", "Quispe", std::nullopt},
      {"MINSA-000456", "Rosa", "Flores", "Ccahuana", "1990-07-02"},
      {"MINAGRI-009901", "ROSA", "FLOREZ", "CCAHUANA", "1990-07-02"},
  };
}

TEST(Agrupar, EjemploDelContrato) {
  const auto r = agrupar(lote_del_contrato(), 0.92);

  ASSERT_EQ(r.pares.size(), 4u);
  EXPECT_EQ(r.pares[0].a, "MINAGRI-004571");
  EXPECT_EQ(r.pares[0].b, "MINSA-000123");
  EXPECT_NEAR(r.pares[0].score, 0.9644, kTolerancia);
  EXPECT_EQ(r.pares[1].a, "MINAGRI-004571");
  EXPECT_EQ(r.pares[1].b, "PRODUCE-000077");
  EXPECT_NEAR(r.pares[1].score, 0.9289, kTolerancia);
  EXPECT_EQ(r.pares[2].a, "MINAGRI-009901");
  EXPECT_EQ(r.pares[2].b, "MINSA-000456");
  EXPECT_NEAR(r.pares[2].score, 0.9778, kTolerancia);
  EXPECT_EQ(r.pares[3].a, "MINSA-000123");
  EXPECT_EQ(r.pares[3].b, "PRODUCE-000077");
  EXPECT_NEAR(r.pares[3].score, 0.9733, kTolerancia);

  const std::vector<std::vector<std::string>> esperados{
      {"MINAGRI-004571", "MINSA-000123", "PRODUCE-000077"},
      {"MINAGRI-009901", "MINSA-000456"},
  };
  EXPECT_EQ(r.grupos, esperados);
}

TEST(Agrupar, SinDuplicadosDevuelveVacio) {
  const std::vector<RegistroPersona> lote{
      {"MINSA-000789", "Ana", "Torres", "Vega", "1975-01-30"},
      {"MINAGRI-001122", "Luis", "Mendoza", "Rojas", "1982-09-09"},
  };
  const auto r = agrupar(lote, 0.92);
  EXPECT_TRUE(r.pares.empty());
  EXPECT_TRUE(r.grupos.empty());
}

TEST(Agrupar, ElBlockingSeparaPorAnioDeNacimiento) {
  // Identicos salvo el anio: caen en bloques distintos y no se comparan.
  const std::vector<RegistroPersona> lote{
      {"A1", "Rosa", "Flores", "Ccahuana", "1990-07-02"},
      {"B1", "Rosa", "Flores", "Ccahuana", "1991-07-02"},
  };
  const auto r = agrupar(lote, 0.92);
  EXPECT_TRUE(r.pares.empty());
  EXPECT_TRUE(r.grupos.empty());
}

TEST(Agrupar, ElBlockingSeparaPorInicialDelPaterno) {
  // Paternos muy parecidos pero con inicial distinta: bloques distintos.
  const std::vector<RegistroPersona> lote{
      {"A1", "Rosa", "Zapata", "Ccahuana", "1990-07-02"},
      {"B1", "Rosa", "Sapata", "Ccahuana", "1990-07-02"},
  };
  const auto r = agrupar(lote, 0.85);
  EXPECT_TRUE(r.pares.empty());
}

TEST(Agrupar, SinFechaSeComparaConTodosLosDeSuInicial) {
  // B1 no tiene fecha: se compara con A1 (1985) y C1 (1986) de inicial Q.
  const std::vector<RegistroPersona> lote{
      {"A1", "José", "Quispe", std::nullopt, "1985-03-14"},
      {"B1", "JOSE", "QUISPE", std::nullopt, std::nullopt},
      {"C1", "Jose", "Quispe", std::nullopt, "1986-03-14"},
  };
  const auto r = agrupar(lote, 0.92);
  // A1-C1 no se comparan (anios distintos); B1 une a los tres.
  ASSERT_EQ(r.pares.size(), 2u);
  EXPECT_EQ(r.pares[0].a, "A1");
  EXPECT_EQ(r.pares[0].b, "B1");
  EXPECT_EQ(r.pares[1].a, "B1");
  EXPECT_EQ(r.pares[1].b, "C1");
  const std::vector<std::vector<std::string>> esperados{{"A1", "B1", "C1"}};
  EXPECT_EQ(r.grupos, esperados);
}

TEST(Agrupar, LosGruposSonTransitivosSinParDirecto) {
  // A~B y B~C superan el umbral; A~C no (maternos muy distintos). El grupo
  // junta a los tres aunque el par A-C no exista.
  const std::vector<RegistroPersona> lote{
      {"A1", "José", "Quispe", "Mamani", "1985-03-14"},
      {"B1", "JOSE", "QUISPE", std::nullopt, "1985-03-14"},
      {"C1", "Jose", "Quispe", "Ticona", "1985-03-14"},
  };
  const auto r = agrupar(lote, 0.92);
  ASSERT_EQ(r.pares.size(), 2u);
  EXPECT_EQ(r.pares[0].a, "A1");
  EXPECT_EQ(r.pares[0].b, "B1");
  EXPECT_EQ(r.pares[1].a, "B1");
  EXPECT_EQ(r.pares[1].b, "C1");
  const std::vector<std::vector<std::string>> esperados{{"A1", "B1", "C1"}};
  EXPECT_EQ(r.grupos, esperados);
}

TEST(Agrupar, DosRegistrosSinFechaSeComparanEntreSi) {
  // Mutante MOT-15: el arranque x + 1 del lazo de pares sin fecha.
  const std::vector<RegistroPersona> lote{
      {"A1", "José", "Quispe", std::nullopt, std::nullopt},
      {"B1", "JOSE", "QUISPE", std::nullopt, std::nullopt},
  };
  const auto r = agrupar(lote, 0.92);
  ASSERT_EQ(r.pares.size(), 1u);
  EXPECT_EQ(r.pares[0].a, "A1");
  EXPECT_EQ(r.pares[0].b, "B1");
}

TEST(Agrupar, UnPaternoDeUnaSolaEnieFormaBloquePorSuInicial) {
  // Mutante MOT-15: el limite size() >= 2 de inicial_de. Un paterno que es
  // solo "Ñ" (2 bytes) comparte bloque con los que empiezan con Ñ.
  const std::vector<RegistroPersona> lote{
      {"A1", "Rosa", "Ñ", std::nullopt, "1990-01-01"},
      {"B1", "ROSA", "Ña", std::nullopt, "1990-01-01"},
  };
  // JW(Ñ, ÑA) = 0.85 -> total (1 + 0.85) / 2 = 0.925 >= 0.92.
  const auto r = agrupar(lote, 0.92);
  ASSERT_EQ(r.pares.size(), 1u);
  EXPECT_NEAR(r.pares[0].score, 0.925, kTolerancia);
}

TEST(Agrupar, UmbralInclusivoSobreElScorePublicado) {
  // El contrato publica los scores con 4 decimales y el umbral es inclusivo
  // sobre ese valor. MARIA/MRIA da 47/50 y QUISPE/QAISPE 9/10: el total es
  // exactamente 23/25 = 0.92, pero el double crudo sale
  // 0.91999999999999993 < 0.92 y el par quedaria fuera sin redondear.
  const std::vector<RegistroPersona> lote{
      {"A1", "Maria", "Quispe", std::nullopt, "1990-01-01"},
      {"B1", "MRIA", "QAISPE", std::nullopt, "1990-01-01"},
  };
  const auto r = agrupar(lote, 0.92);
  ASSERT_EQ(r.pares.size(), 1u);
  EXPECT_EQ(r.pares[0].score, 0.92);
  const std::vector<std::vector<std::string>> esperados{{"A1", "B1"}};
  EXPECT_EQ(r.grupos, esperados);
}

TEST(Agrupar, LoteVacioODeUnoDevuelveVacio) {
  EXPECT_TRUE(agrupar({}, 0.92).pares.empty());
  const std::vector<RegistroPersona> uno{
      {"A1", "Ana", "Torres", std::nullopt, std::nullopt}};
  const auto r = agrupar(uno, 0.92);
  EXPECT_TRUE(r.pares.empty());
  EXPECT_TRUE(r.grupos.empty());
}

}  // namespace
