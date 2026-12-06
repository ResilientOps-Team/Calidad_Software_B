#include <gtest/gtest.h>

#include <string>
#include <utility>
#include <vector>

#include "api/validacion.hpp"
#include "application/nombres.hpp"

namespace {

using json = nlohmann::json;
using motor::api::validar_normalizar;
using Errores = std::vector<std::pair<std::string, std::string>>;  // {puntero, detalle}

Errores errores(const std::vector<ated::chasis::ErrorDeCampo>& lista) {
  Errores salida;
  for (const auto& error : lista) {
    salida.emplace_back(error.puntero, error.detalle);
  }
  return salida;
}

Errores normalizar(const std::string& cuerpo) { return errores(validar_normalizar(json::parse(cuerpo))); }

std::string repetir(const std::string& texto, int veces) {
  std::string salida;
  for (int i = 0; i < veces; ++i) {
    salida += texto;
  }
  return salida;
}

// Un valor de /normalizar con `valor` (texto JSON ya escapado).
Errores un_valor(const std::string& valor) { return normalizar(R"({"valores":[)" + valor + "]}"); }

// --- La regla del dominio ---------------------------------------------------

TEST(QuedaVacioAlNormalizar, SoloLoQueNormalizarQuita) {
  using motor::aplicacion::queda_vacio_al_normalizar;
  EXPECT_TRUE(queda_vacio_al_normalizar(""));
  EXPECT_TRUE(queda_vacio_al_normalizar("   "));
  EXPECT_TRUE(queda_vacio_al_normalizar(" \t\r\n"));
  EXPECT_FALSE(queda_vacio_al_normalizar(" a "));
  EXPECT_FALSE(queda_vacio_al_normalizar("\xC2\xA0"));  // NBSP: normalizar no lo quita (#136)
}

// --- /normalizar --------------------------------------------------------------

TEST(ValidarNormalizar, CuerpoValido) {
  EXPECT_EQ(normalizar(R"({"valores":["Ana María","de la Cruz"]})"), Errores{});
}

TEST(ValidarNormalizar, LaRaizDebeSerUnObjeto) {
  EXPECT_EQ(normalizar("[]"), (Errores{{"#", "debe ser un objeto"}}));
  EXPECT_EQ(normalizar("null"), (Errores{{"#", "debe ser un objeto"}}));
}

TEST(ValidarNormalizar, CamposObligatoriosYSobrantes) {
  EXPECT_EQ(normalizar("{}"), (Errores{{"#/valores", "campo obligatorio"}}));
  EXPECT_EQ(normalizar(R"({"valores":["A"],"b":1,"a b":2})"),
            (Errores{{"#/a%20b", "campo no permitido"}, {"#/b", "campo no permitido"}}));
}

TEST(ValidarNormalizar, LimitesDelArreglo) {
  EXPECT_EQ(normalizar(R"({"valores":"A"})"), (Errores{{"#/valores", "debe ser un arreglo"}}));
  EXPECT_EQ(normalizar(R"({"valores":[]})"), (Errores{{"#/valores", "debe tener al menos 1 valor"}}));
  EXPECT_EQ(normalizar(R"({"valores":[)" + repetir(R"("A",)", 9999) + R"("A"]})"), Errores{});
  EXPECT_EQ(normalizar(R"({"valores":[)" + repetir(R"("A",)", 10000) + R"("A"]})"),
            (Errores{{"#/valores", "supera los 10000 valores"}}));
}

TEST(ValidarNormalizar, CadaValorEsUnNombre) {
  EXPECT_EQ(un_valor("1"), (Errores{{"#/valores/0", "debe ser un texto"}}));
  EXPECT_EQ(un_valor("null"), (Errores{{"#/valores/0", "debe ser un texto"}}));
  EXPECT_EQ(un_valor(R"("")"), (Errores{{"#/valores/0", "no puede estar vacío"}}));
  EXPECT_EQ(un_valor(R"("   ")"), (Errores{{"#/valores/0", "queda vacío al normalizarlo"}}));
  EXPECT_EQ(un_valor(R"("\t\n")"), (Errores{{"#/valores/0", "queda vacío al normalizarlo"}}));
}

// `pattern: '\S'` con \s de ECMA-262 (§12.2 y §12.3): NBSP, U+3000, U+2028,
// U+FEFF... son espacios aunque normalizar no los quite.
TEST(ValidarNormalizar, SoloEspaciosDeUnicodeNoCumplenElPatron) {
  for (const char* valor : {R"(" ")", R"("　 ")", R"("﻿   ")",
                            R"("   \u000b\u000c")"}) {
    EXPECT_EQ(un_valor(valor), (Errores{{"#/valores/0", "solo tiene espacios"}})) << valor;
  }
  EXPECT_EQ(un_valor(R"(" A")"), Errores{});
  EXPECT_EQ(un_valor(R"("​")"), Errores{});  // ZWSP es Cf, no Zs: no es \s
}

// maxLength cuenta code points (JSON Schema Validation §6.3.1, RFC 8259).
TEST(ValidarNormalizar, LaLongitudSeCuentaEnCodePoints) {
  EXPECT_EQ(un_valor("\"" + repetir("Ñ", 100) + "\""), Errores{});
  EXPECT_EQ(un_valor("\"" + repetir("Ñ", 101) + "\""),
            (Errores{{"#/valores/0", "supera los 100 caracteres"}}));
  EXPECT_EQ(un_valor("\"" + repetir("\xF0\x9F\x98\x80", 100) + "\""), Errores{});  // fuera del BMP
  EXPECT_EQ(un_valor("\"" + repetir("A", 101) + "\""),
            (Errores{{"#/valores/0", "supera los 100 caracteres"}}));
}

TEST(ValidarNormalizar, TodosLosErroresEnOrden) {
  EXPECT_EQ(normalizar(R"({"valores":["A",1,"","B","  "]})"),
            (Errores{{"#/valores/1", "debe ser un texto"},
                     {"#/valores/2", "no puede estar vacío"},
                     {"#/valores/4", "queda vacío al normalizarlo"}}));
}

}  // namespace
