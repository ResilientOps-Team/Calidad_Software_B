#include "domain/similitud.hpp"

#include <gtest/gtest.h>

namespace {

using motor::dominio::jaro_winkler;

constexpr double kTolerancia = 1e-6;

TEST(JaroWinkler, IdenticasValenUno) {
  EXPECT_DOUBLE_EQ(jaro_winkler("MARTHA", "MARTHA"), 1.0);
}

TEST(JaroWinkler, SinCoincidenciasValeCero) {
  EXPECT_DOUBLE_EQ(jaro_winkler("ABC", "XYZ"), 0.0);
}

TEST(JaroWinkler, AmbasVaciasValenUno) {
  EXPECT_DOUBLE_EQ(jaro_winkler("", ""), 1.0);
}

TEST(JaroWinkler, UnaVaciaValeCero) {
  EXPECT_DOUBLE_EQ(jaro_winkler("MARTHA", ""), 0.0);
  EXPECT_DOUBLE_EQ(jaro_winkler("", "MARTHA"), 0.0);
}

// Valores clasicos de la literatura (Winkler 1990).
TEST(JaroWinkler, TransposicionMarthaMarhta) {
  EXPECT_NEAR(jaro_winkler("MARTHA", "MARHTA"), 0.961111, kTolerancia);
}

TEST(JaroWinkler, DwayneDuane) {
  EXPECT_NEAR(jaro_winkler("DWAYNE", "DUANE"), 0.84, kTolerancia);
}

TEST(JaroWinkler, DixonDicksonx) {
  EXPECT_NEAR(jaro_winkler("DIXON", "DICKSONX"), 0.813333, kTolerancia);
}

TEST(JaroWinkler, EsSimetrica) {
  EXPECT_DOUBLE_EQ(jaro_winkler("GONZALES", "GONZALEZ"),
                   jaro_winkler("GONZALEZ", "GONZALES"));
}

TEST(JaroWinkler, LaEnieCuentaComoUnaSolaLetra) {
  // La Ñ ocupa 2 bytes en UTF-8; debe pesar igual que cualquier otra letra
  // sustituida. Valores verificados contra rapidfuzz y jellyfish.
  EXPECT_NEAR(jaro_winkler("NUÑEZ", "NUNEZ"), jaro_winkler("NUMEZ", "NUNEZ"),
              kTolerancia);
  EXPECT_NEAR(jaro_winkler("IBAÑEZ", "IBANEZ"), jaro_winkler("IBAMEZ", "IBANEZ"),
              kTolerancia);
  EXPECT_NEAR(jaro_winkler("IBAÑEZ", "IBANEZ"), 0.922222, kTolerancia);
}

TEST(JaroWinkler, PrefijoComunSubeElPuntaje) {
  // Mismo numero de diferencias, pero PEREZ/PERES comparten prefijo y
  // ZEREP/SEREP no comparten el primer caracter.
  EXPECT_GT(jaro_winkler("PEREZ", "PERES"), jaro_winkler("ZEREP", "SEREP"));
}

}  // namespace
