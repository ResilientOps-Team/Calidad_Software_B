#include <gtest/gtest.h>

#include <string>
#include <vector>

#include "api/puntero.hpp"

namespace {

using motor::api::puntero_fragmento;

// Tabla de RFC 6901 §6 (representacion como fragmento URI).
TEST(Puntero, EjemplosDeRfc6901) {
  EXPECT_EQ(puntero_fragmento({}), "#");
  EXPECT_EQ(puntero_fragmento({"foo"}), "#/foo");
  EXPECT_EQ(puntero_fragmento({"foo", "0"}), "#/foo/0");
  EXPECT_EQ(puntero_fragmento({""}), "#/");
  EXPECT_EQ(puntero_fragmento({"a/b"}), "#/a~1b");
  EXPECT_EQ(puntero_fragmento({"c%d"}), "#/c%25d");
  EXPECT_EQ(puntero_fragmento({"e^f"}), "#/e%5Ef");
  EXPECT_EQ(puntero_fragmento({"g|h"}), "#/g%7Ch");
  EXPECT_EQ(puntero_fragmento({"i\\j"}), "#/i%5Cj");
  EXPECT_EQ(puntero_fragmento({"k\"l"}), "#/k%22l");
  EXPECT_EQ(puntero_fragmento({" "}), "#/%20");
  EXPECT_EQ(puntero_fragmento({"m~n"}), "#/m~0n");
}

TEST(Puntero, LosBytesUtf8VanConPorcentajeEnMayusculas) {
  EXPECT_EQ(puntero_fragmento({"NUÑEZ"}), "#/NU%C3%91EZ");
}

TEST(Puntero, ConservaLoQueAdmiteElFragmento) {
  // unreserved, sub-delims, ":", "@", "?" (RFC 3986 §3.5)
  EXPECT_EQ(puntero_fragmento({"Az09-._!$&'()*+,;=:@?"}), "#/Az09-._!$&'()*+,;=:@?");
}

TEST(Puntero, ElCaminoDelContrato) {
  EXPECT_EQ(puntero_fragmento({"registros", "1532", "fecha_nacimiento"}),
            "#/registros/1532/fecha_nacimiento");
}

}  // namespace
