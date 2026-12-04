#include "domain/normalizador.hpp"

#include <gtest/gtest.h>

namespace {

using motor::dominio::normalizar;

TEST(Normalizador, ConvierteAMayusculas) {
  EXPECT_EQ(normalizar("jose"), "JOSE");
}

TEST(Normalizador, EliminaTildes) {
  EXPECT_EQ(normalizar("JOSÉ"), "JOSE");
  EXPECT_EQ(normalizar("maría pérez"), "MARIA PEREZ");
  EXPECT_EQ(normalizar("agüero"), "AGUERO");
}

TEST(Normalizador, ConservaLaEnie) {
  EXPECT_EQ(normalizar("NUÑEZ"), "NUÑEZ");
  EXPECT_EQ(normalizar("muñoz ibáñez"), "MUÑOZ IBAÑEZ");
}

TEST(Normalizador, CadenaVaciaQuedaVacia) {
  EXPECT_EQ(normalizar(""), "");
}

TEST(Normalizador, ColapsaEspacios) {
  EXPECT_EQ(normalizar("  juan   carlos  "), "JUAN CARLOS");
  EXPECT_EQ(normalizar("ana\tmaria"), "ANA MARIA");
}

TEST(Normalizador, UnificaParticulas) {
  EXPECT_EQ(normalizar("Dela Cruz"), "DE LA CRUZ");
  EXPECT_EQ(normalizar("DELOS SANTOS"), "DE LOS SANTOS");
  EXPECT_EQ(normalizar("del aguila"), "DEL AGUILA");
}

TEST(Normalizador, EsIdempotente) {
  const std::string una_vez = normalizar("  José   Dela Cruz Nuñez ");
  EXPECT_EQ(normalizar(una_vez), una_vez);
}

}  // namespace
