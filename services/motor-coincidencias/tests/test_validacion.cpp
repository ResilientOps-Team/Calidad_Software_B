#include <gtest/gtest.h>

#include <chrono>
#include <cstdio>
#include <string>
#include <utility>
#include <vector>

#include "api/validacion.hpp"
#include "application/nombres.hpp"

namespace {

using json = nlohmann::json;
using motor::api::validar_agrupar;
using motor::api::validar_comparar;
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
Errores comparar(const std::string& cuerpo) { return errores(validar_comparar(json::parse(cuerpo))); }
Errores agrupar(const std::string& cuerpo) { return errores(validar_agrupar(json::parse(cuerpo))); }

std::string repetir(const std::string& texto, int veces) {
  std::string salida;
  for (int i = 0; i < veces; ++i) {
    salida += texto;
  }
  return salida;
}

// Un valor de /normalizar con `valor` (texto JSON ya escapado).
Errores un_valor(const std::string& valor) { return normalizar(R"({"valores":[)" + valor + "]}"); }

const std::string kRegistro = R"({"id":"R1","nombres":"José","apellido_paterno":"Quispe"})";

// Un /comparar con `b` valido y `a` = kRegistro con `campos` agregados.
Errores registro_con(const std::string& campos) {
  auto a = kRegistro;
  a.insert(a.size() - 1, "," + campos);
  return comparar(R"({"a":)" + a + R"(,"b":)" + kRegistro + "}");
}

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

// --- /comparar y el esquema Registro -----------------------------------------

TEST(ValidarComparar, CuerpoValido) {
  EXPECT_EQ(comparar(R"({"a":)" + kRegistro + R"(,"b":)" + kRegistro + "}"), Errores{});
  EXPECT_EQ(registro_con(R"("apellido_materno":"Mamani","fecha_nacimiento":"1985-03-14")"), Errores{});
}

TEST(ValidarComparar, AyBObligatoriosYObjetos) {
  EXPECT_EQ(comparar(R"({"a":)" + kRegistro + "}"), (Errores{{"#/b", "campo obligatorio"}}));
  EXPECT_EQ(comparar(R"({"a":[],"b":)" + kRegistro + R"(,"c":0})"),
            (Errores{{"#/a", "debe ser un objeto"}, {"#/c", "campo no permitido"}}));
}

TEST(ValidarComparar, CamposDelRegistro) {
  EXPECT_EQ(comparar(R"({"a":{"x":1},"b":{"id":"B","nombres":"A","apellido_paterno":5}})"),
            (Errores{{"#/a/id", "campo obligatorio"},
                     {"#/a/nombres", "campo obligatorio"},
                     {"#/a/apellido_paterno", "campo obligatorio"},
                     {"#/a/x", "campo no permitido"},
                     {"#/b/apellido_paterno", "debe ser un texto"}}));
}

TEST(ValidarComparar, IdDelRegistro) {
  const std::string kDetalle =
      "debe tener de 1 a 64 caracteres entre A-Z, a-z, 0-9, punto, guion y guion bajo";
  for (const std::string& id : std::vector<std::string>{
           R"("")", R"("a b")", R"("NUÑEZ")", R"("a/b")", "\"" + repetir("x", 65) + "\""}) {
    auto cuerpo = kRegistro;
    cuerpo.replace(cuerpo.find(R"("R1")"), 4, id);
    EXPECT_EQ(comparar(R"({"a":)" + cuerpo + R"(,"b":)" + kRegistro + "}"),
              (Errores{{"#/a/id", kDetalle}}))
        << id;
  }
  auto numerico = kRegistro;
  numerico.replace(numerico.find(R"("R1")"), 4, "7");
  EXPECT_EQ(comparar(R"({"a":)" + numerico + R"(,"b":)" + kRegistro + "}"),
            (Errores{{"#/a/id", "debe ser un texto"}}));
  auto largo = kRegistro;
  largo.replace(largo.find("R1"), 2, repetir("x", 64));
  EXPECT_EQ(comparar(R"({"a":)" + largo + R"(,"b":)" + kRegistro + "}"), Errores{});
}

TEST(ValidarComparar, ApellidoMaterno) {
  EXPECT_EQ(registro_con(R"("apellido_materno":null)"), Errores{});
  EXPECT_EQ(registro_con(R"("apellido_materno":"")"),
            (Errores{{"#/a/apellido_materno", "no puede estar vacío"}}));
  EXPECT_EQ(registro_con(R"("apellido_materno":"  ")"),
            (Errores{{"#/a/apellido_materno", "queda vacío al normalizarlo"}}));
  EXPECT_EQ(registro_con(R"("apellido_materno":3)"),
            (Errores{{"#/a/apellido_materno", "debe ser un texto o null"}}));
}

// full-date de RFC 3339 §5.6 con el calendario real (bisiestos: Apendice C).
TEST(ValidarComparar, FechaDeNacimiento) {
  for (const char* fecha : {"null", R"("2000-02-29")", R"("2024-02-29")", R"("1999-12-31")",
                            R"("0001-01-01")"}) {
    EXPECT_EQ(registro_con(std::string(R"("fecha_nacimiento":)") + fecha), Errores{}) << fecha;
  }
  for (const char* fecha : {R"("1990-02-30")", R"("1900-02-29")", R"("2023-02-29")",
                            R"("1990-04-31")", R"("1990-13-01")", R"("1990-00-10")",
                            R"("1990-01-00")"}) {
    EXPECT_EQ(registro_con(std::string(R"("fecha_nacimiento":)") + fecha),
              (Errores{{"#/a/fecha_nacimiento", "la fecha no existe en el calendario"}}))
        << fecha;
  }
  for (const char* fecha : {R"("")", R"("1990-2-3")", R"("1990/02/03")", R"("19900203")",
                            R"("1990-02-03T00:00:00Z")", R"("ab90-02-03")"}) {
    EXPECT_EQ(registro_con(std::string(R"("fecha_nacimiento":)") + fecha),
              (Errores{{"#/a/fecha_nacimiento", "debe ser una fecha AAAA-MM-DD"}}))
        << fecha;
  }
  EXPECT_EQ(registro_con(R"("fecha_nacimiento":19900203)"),
            (Errores{{"#/a/fecha_nacimiento", "debe ser un texto o null"}}));
}

// Contra la referencia de la libreria estandar (calendario gregoriano), con
// los anios que deciden los bisiestos y meses y dias fuera de rango.
TEST(ValidarComparar, LaFechaCoincideConStdChrono) {
  const auto b = json::parse(kRegistro);
  for (const int anio : {0, 4, 100, 400, 1600, 1900, 1985, 2000, 2023, 2024, 2100, 9999}) {
    for (int mes = 0; mes <= 13; ++mes) {
      for (int dia = 0; dia <= 32; ++dia) {
        char fecha[16];
        std::snprintf(fecha, sizeof fecha, "%04d-%02d-%02d", anio % 10000, mes % 100, dia % 100);
        auto a = b;
        a["fecha_nacimiento"] = fecha;
        const bool existe = std::chrono::year_month_day{std::chrono::year{anio},
                                                        std::chrono::month{static_cast<unsigned>(mes)},
                                                        std::chrono::day{static_cast<unsigned>(dia)}}
                                .ok();
        EXPECT_EQ(validar_comparar(json{{"a", a}, {"b", b}}).empty(), existe) << fecha;
      }
    }
  }
}

TEST(ValidarComparar, ElMismoIdEnAyBEsValido) {
  EXPECT_EQ(comparar(R"({"a":)" + kRegistro + R"(,"b":)" + kRegistro + "}"), Errores{});
}

// --- /agrupar -----------------------------------------------------------------

TEST(ValidarAgrupar, CuerpoValido) {
  EXPECT_EQ(agrupar(R"({"registros":[],"umbral":0.92})"), Errores{});
  EXPECT_EQ(agrupar(R"({"umbral":1,"registros":[)" + kRegistro + "]}"), Errores{});
}

TEST(ValidarAgrupar, Umbral) {
  EXPECT_EQ(agrupar(R"({"registros":[]})"), (Errores{{"#/umbral", "campo obligatorio"}}));
  for (const char* umbral : {"0.85", "1", "1.0", "0.9999"}) {
    EXPECT_EQ(agrupar(std::string(R"({"registros":[],"umbral":)") + umbral + "}"), Errores{}) << umbral;
  }
  for (const char* umbral : {"0.8499999", "1.0000001", "-1", "0"}) {
    EXPECT_EQ(agrupar(std::string(R"({"registros":[],"umbral":)") + umbral + "}"),
              (Errores{{"#/umbral", "debe estar entre 0.85 y 1"}}))
        << umbral;
  }
  for (const char* umbral : {R"("0.9")", "true", "null"}) {
    EXPECT_EQ(agrupar(std::string(R"({"registros":[],"umbral":)") + umbral + "}"),
              (Errores{{"#/umbral", "debe ser un número"}}))
        << umbral;
  }
}

TEST(ValidarAgrupar, Registros) {
  EXPECT_EQ(agrupar(R"({"umbral":0.9})"), (Errores{{"#/registros", "campo obligatorio"}}));
  EXPECT_EQ(agrupar(R"({"umbral":0.9,"registros":{}})"),
            (Errores{{"#/registros", "debe ser un arreglo"}}));
  const auto demasiados = agrupar(R"({"umbral":0.9,"registros":[)" +
                                 repetir(R"({"id":"x"},)", 10000) + R"({"id":"x"}]})");
  ASSERT_FALSE(demasiados.empty());
  EXPECT_EQ(demasiados.front(),
            (std::pair<std::string, std::string>{"#/registros", "supera los 10000 registros"}));
}

// Ejemplo del contrato (openapi.yaml, 422 de /agrupar): umbral antes que registros.
TEST(ValidarAgrupar, IdRepetidoYUmbralComoEnElContrato) {
  std::string registros;
  for (const char* id : {"A", "MINSA-000123", "B", "MINSA-000123"}) {
    registros += std::string(registros.empty() ? "" : ",") + R"({"id":")" + id +
                 R"(","nombres":"Ana","apellido_paterno":"Paz"})";
  }
  EXPECT_EQ(agrupar(R"({"registros":[)" + registros + R"(],"umbral":0.5})"),
            (Errores{{"#/umbral", "debe estar entre 0.85 y 1"},
                     {"#/registros/3/id", "id repetido en el lote: MINSA-000123"}}));
}

TEST(ValidarAgrupar, TodosLosErroresDeTodosLosRegistros) {
  const auto resultado = agrupar(R"({"umbral":0.9,"registros":[
      {"id":"A","nombres":"","apellido_paterno":"Paz","fecha_nacimiento":"1990-02-30"},
      {"id":"B","nombres":"Eva","apellido_paterno":"Paz"},
      {"id":"A","nombres":"Eva","apellido_paterno":"","extra":true}]})");
  EXPECT_EQ(resultado, (Errores{{"#/registros/0/nombres", "no puede estar vacío"},
                                {"#/registros/0/fecha_nacimiento", "la fecha no existe en el calendario"},
                                {"#/registros/2/id", "id repetido en el lote: A"},
                                {"#/registros/2/apellido_paterno", "no puede estar vacío"},
                                {"#/registros/2/extra", "campo no permitido"}}));
}

}  // namespace
