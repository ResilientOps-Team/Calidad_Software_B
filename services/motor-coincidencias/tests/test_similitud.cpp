#include "domain/similitud.hpp"

#include <gtest/gtest.h>

namespace {

using motor::dominio::jaro_winkler;
using motor::dominio::levenshtein;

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

TEST(JaroWinkler, SinBonoDePrefijoConJaroBajo) {
  // strcmp95 (Winkler): el bono de prefijo solo se aplica si el Jaro base
  // supera 0.7. CHAVEZ/CHOQUE: jaro = 2/3 con prefijo comun CH -> sin bono.
  // Valor verificado contra rapidfuzz y jellyfish.
  EXPECT_NEAR(jaro_winkler("CHAVEZ", "CHOQUE"), 0.666667, kTolerancia);
}

TEST(JaroWinkler, TransposicionesImparesSeTruncan) {
  // El matching greedy puede dejar un numero impar de desajustes; strcmp95
  // trunca la mitad (3 desajustes -> 1 transposicion). TICONA/HANCCO da
  // 0.555556 en rapidfuzz y jellyfish.
  EXPECT_NEAR(jaro_winkler("TICONA", "HANCCO"), 0.555556, kTolerancia);
}

TEST(JaroWinkler, DosCadenasDeUnaLetraIgualesValenUno) {
  // Mutante MOT-15 (revision del PR): con una sola letra la ventana de Jaro
  // es 0 porque max(1,1)/2 - 1 se topa en 0. Si la formula de la ventana se
  // rompe, el desborde en size_t deja sin coincidencias y "A" frente a "A"
  // daria 0 en vez de 1.
  EXPECT_DOUBLE_EQ(jaro_winkler("A", "A"), 1.0);
  EXPECT_DOUBLE_EQ(jaro_winkler("Ñ", "Ñ"), 1.0);
}

TEST(JaroWinkler, DosLetrasMultibyteDistintasNoSonIguales) {
  // Mutante MOT-15: el lazo que acumula los bytes de continuacion. Si se
  // pierde, Ñ y á colapsan al mismo code point y parecerian identicas.
  EXPECT_DOUBLE_EQ(jaro_winkler("Ñ", "á"), 0.0);
}

TEST(JaroWinkler, ElBonoDePrefijoSeTopaEnCuatroLetras) {
  // Mutante MOT-15: el tope kMaxPrefijo. CASTILLO/CASTILLA comparten 7
  // letras de prefijo pero el bono usa 4: 0.95 en rapidfuzz y jellyfish.
  EXPECT_NEAR(jaro_winkler("CASTILLO", "CASTILLA"), 0.95, kTolerancia);
}

TEST(JaroWinkler, PrefijoComunSubeElPuntaje) {
  // Mismo numero de diferencias, pero PEREZ/PERES comparten prefijo y
  // ZEREP/SEREP no comparten el primer caracter.
  EXPECT_GT(jaro_winkler("PEREZ", "PERES"), jaro_winkler("ZEREP", "SEREP"));
}

TEST(Levenshtein, IdenticasValenCero) {
  EXPECT_EQ(levenshtein("MARTHA", "MARTHA"), 0u);
  EXPECT_EQ(levenshtein("", ""), 0u);
}

TEST(Levenshtein, ValoresClasicos) {
  EXPECT_EQ(levenshtein("KITTEN", "SITTING"), 3u);
  EXPECT_EQ(levenshtein("FLAW", "LAWN"), 2u);
}

TEST(Levenshtein, CadenaVaciaCuestaElLargoDeLaOtra) {
  EXPECT_EQ(levenshtein("MARTHA", ""), 6u);
  EXPECT_EQ(levenshtein("", "MARTHA"), 6u);
}

TEST(Levenshtein, LaEnieCuentaComoUnaSolaEdicion) {
  EXPECT_EQ(levenshtein("NUÑEZ", "NUNEZ"), 1u);
  EXPECT_EQ(levenshtein("IBAÑEZ", "IBAÑEZ"), 0u);
}

TEST(Levenshtein, UnaSustitucionValeUno) {
  EXPECT_EQ(levenshtein("GONZALES", "GONZALEZ"), 1u);
  EXPECT_EQ(levenshtein("FLORES", "FLOREZ"), 1u);
}

TEST(Levenshtein, LetrasDeTresYCuatroBytesCuentanComoUna) {
  // Mutantes MOT-15: limites de la decodificacion UTF-8 (lideres 0xE0 y
  // 0xF0). ก ocupa 3 bytes y el emoji 4; cada uno es un solo code point.
  EXPECT_EQ(levenshtein("ก", "x"), 1u);
  EXPECT_EQ(levenshtein("😀x", "x"), 1u);
}

TEST(Levenshtein, EsSimetrica) {
  EXPECT_EQ(levenshtein("QUISPE", "QUILCA"), levenshtein("QUILCA", "QUISPE"));
}

}  // namespace
