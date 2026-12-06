#include "ated/chasis/traza.hpp"

#include <gtest/gtest.h>

#include <algorithm>
#include <cstdint>
#include <memory>
#include <ostream>
#include <string>
#include <utility>
#include <vector>

namespace {

using ated::chasis::parsear_traceparent;

// Ejemplo de la seccion 3.2.2.6 de W3C Trace Context.
constexpr const char* kValida = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01";
constexpr const char* kTraceId = "4bf92f3577b34da6a3ce929d0e0e4736";
constexpr const char* kParentId = "00f067aa0ba902b7";

TEST(Traceparent, AceptaLaCabeceraValida) {
  const auto traza = parsear_traceparent(kValida);
  ASSERT_TRUE(traza.has_value());
  EXPECT_EQ(traza->trace_id, kTraceId);
  EXPECT_EQ(traza->parent_id, kParentId);
  EXPECT_EQ(traza->flags, 0x01);
}

TEST(Traceparent, AceptaFlagsSinMuestreo) {
  const auto traza = parsear_traceparent("00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-00");
  ASSERT_TRUE(traza.has_value());
  EXPECT_EQ(traza->flags, 0x00);
}

// Seccion 3.2.4: una version superior se parsea con el formato de la 00 y
// se ignoran los campos que vengan despues de los flags.
TEST(Traceparent, VersionSuperiorConCamposExtraUsaLosTresPrimeros) {
  const auto traza =
      parsear_traceparent("01-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01-campo-futuro");
  ASSERT_TRUE(traza.has_value());
  EXPECT_EQ(traza->trace_id, kTraceId);
  EXPECT_EQ(traza->parent_id, kParentId);
  EXPECT_EQ(traza->flags, 0x01);
}

TEST(Traceparent, VersionSuperiorSinCamposExtraEsValida) {
  const auto traza = parsear_traceparent("cc-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01");
  ASSERT_TRUE(traza.has_value());
  EXPECT_EQ(traza->trace_id, kTraceId);
}

struct CasoInvalido {
  const char* nombre;
  std::string cabecera;
};

// Sin PrintTo, GoogleTest imprime los bytes crudos del caso al registrar la
// prueba, incluido el bufer sin inicializar del std::string (Valgrind:
// "Use of uninitialised value" en PrintBytesInObjectTo).
void PrintTo(const CasoInvalido& caso, std::ostream* salida) {
  *salida << caso.nombre << ": '" << caso.cabecera << "'";
}

class TraceparentInvalido : public ::testing::TestWithParam<CasoInvalido> {};

TEST_P(TraceparentInvalido, SeIgnora) {
  EXPECT_FALSE(parsear_traceparent(GetParam().cabecera).has_value())
      << "cabecera: '" << GetParam().cabecera << "'";
}

const std::string kTrace = "4bf92f3577b34da6a3ce929d0e0e4736";
const std::string kParent = "00f067aa0ba902b7";

INSTANTIATE_TEST_SUITE_P(
    W3C, TraceparentInvalido,
    ::testing::Values(
        CasoInvalido{"Vacia", ""},
        CasoInvalido{"Basura", "basura"},
        // 3.2.2: HEXDIGLC, solo hexadecimal en minuscula.
        CasoInvalido{"TraceIdEnMayusculas", "00-4BF92F3577B34DA6A3CE929D0E0E4736-" + kParent + "-01"},
        CasoInvalido{"ParentIdEnMayusculas", "00-" + kTrace + "-00F067AA0BA902B7-01"},
        CasoInvalido{"VersionEnMayusculas", "0A-" + kTrace + "-" + kParent + "-01"},
        CasoInvalido{"TraceIdNoHex", "00-4bf92f3577b34da6a3ce929d0e0e473g-" + kParent + "-01"},
        CasoInvalido{"FlagsNoHex", "00-" + kTrace + "-" + kParent + "-0x"},
        // 3.2.2.3 y 3.2.2.4: todo ceros es invalido.
        CasoInvalido{"TraceIdTodoCeros", "00-00000000000000000000000000000000-" + kParent + "-01"},
        CasoInvalido{"ParentIdTodoCeros", "00-" + kTrace + "-0000000000000000-01"},
        // 3.2.2.1: la version ff esta prohibida.
        CasoInvalido{"VersionFF", "ff-" + kTrace + "-" + kParent + "-01"},
        // 3.2.2.2: la version 00 tiene exactamente 55 caracteres.
        CasoInvalido{"Version00Corta", "00-" + kTrace + "-" + kParent + "-1"},
        CasoInvalido{"Version00ConCamposExtra", "00-" + kTrace + "-" + kParent + "-01-extra"},
        CasoInvalido{"TraceIdCorto", "00-4bf92f3577b34da6a3ce929d0e0e473-" + kParent + "-01"},
        CasoInvalido{"SeparadorIncorrecto", "00_" + kTrace + "_" + kParent + "_01"},
        // 3.2.4: version superior mas corta que 55, o sin guion tras los flags.
        CasoInvalido{"VersionSuperiorCorta", "01-" + kTrace + "-" + kParent},
        CasoInvalido{"VersionSuperiorSinGuionTrasFlags", "01-" + kTrace + "-" + kParent + "-01x"},
        CasoInvalido{"VersionSuperiorTraceIdTodoCeros",
                     "01-00000000000000000000000000000000-" + kParent + "-01-extra"}),
    [](const ::testing::TestParamInfo<CasoInvalido>& info) { return std::string(info.param.nombre); });

// --- Generacion ----------------------------------------------------------

using ated::chasis::FuenteAleatoria;
using ated::chasis::fuente_aleatoria_del_sistema;
using ated::chasis::nuevo_trace_id;
using ated::chasis::traza_de_peticion;

// Devuelve los valores en orden; falla el test si se piden mas.
FuenteAleatoria secuencia(std::vector<std::uint64_t> valores) {
  auto siguiente = std::make_shared<std::size_t>(0);
  return [valores = std::move(valores), siguiente] {
    if (*siguiente >= valores.size()) {
      ADD_FAILURE() << "se pidieron mas valores aleatorios de los previstos";
      return std::uint64_t{1};
    }
    return valores[(*siguiente)++];
  };
}

FuenteAleatoria no_usar() {
  return [] {
    ADD_FAILURE() << "no debia generarse una traza nueva";
    return std::uint64_t{1};
  };
}

// Sin std::regex: con GCC 12 y sanitizers da un falso -Wmaybe-uninitialized.
bool es_trace_id_w3c(const std::string& id) {
  const auto hex = [](char c) { return (c >= '0' && c <= '9') || (c >= 'a' && c <= 'f'); };
  return id.size() == 32 && std::all_of(id.begin(), id.end(), hex) && id != std::string(32, '0');
}

TEST(NuevoTraceId, Son32HexEnMinusculaConLosDosValores) {
  EXPECT_EQ(nuevo_trace_id(secuencia({0x0123456789abcdefULL, 0xfedcba9876543210ULL})),
            "0123456789abcdeffedcba9876543210");
}

TEST(NuevoTraceId, ConservaLosCerosALaIzquierda) {
  EXPECT_EQ(nuevo_trace_id(secuencia({0x1, 0x2})), "00000000000000010000000000000002");
}

TEST(NuevoTraceId, NuncaEsTodoCeros) {
  EXPECT_EQ(nuevo_trace_id(secuencia({0, 0, 0xa, 0xb})), "000000000000000a000000000000000b");
}

// Una fuente rota que solo da ceros no debe colgar al hilo que la llama: tras
// kIntentosTraceId intentos se usa 000...01, que sigue siendo valido.
TEST(NuevoTraceId, UnaFuenteQueSoloDaCerosNoLoCuelga) {
  auto llamadas = std::make_shared<std::size_t>(0);
  // Da 1 despues de 1000 llamadas, para que el test termine aunque no haya tope.
  const FuenteAleatoria solo_ceros = [llamadas] {
    return ++*llamadas > 1000 ? std::uint64_t{1} : std::uint64_t{0};
  };
  const auto id = nuevo_trace_id(solo_ceros);
  EXPECT_LE(*llamadas, 2 * ated::chasis::kIntentosTraceId);
  EXPECT_EQ(id, "00000000000000000000000000000001");
}

TEST(NuevoTraceId, LaFuenteDelSistemaDaIdsValidosYDistintos) {
  const auto azar = fuente_aleatoria_del_sistema();
  const auto uno = nuevo_trace_id(azar);
  const auto otro = nuevo_trace_id(azar);
  EXPECT_TRUE(es_trace_id_w3c(uno)) << uno;
  EXPECT_TRUE(es_trace_id_w3c(otro)) << otro;
  EXPECT_NE(uno, otro);
}

TEST(TrazaDePeticion, UsaLaCabeceraValida) {
  const auto traza = traza_de_peticion(kValida, no_usar());
  EXPECT_EQ(traza.trace_id, kTraceId);
  EXPECT_EQ(traza.parent_id, kParentId);
  EXPECT_EQ(traza.flags, 0x01);
}

TEST(TrazaDePeticion, SinCabeceraIniciaUnaTrazaNueva) {
  const auto traza = traza_de_peticion("", secuencia({0x1, 0x2}));
  EXPECT_EQ(traza.trace_id, "00000000000000010000000000000002");
  EXPECT_EQ(traza.parent_id, "");
  EXPECT_EQ(traza.flags, 0x00);
}

TEST(TrazaDePeticion, ConCabeceraInvalidaIniciaUnaTrazaNueva) {
  const auto traza =
      traza_de_peticion("00-4BF92F3577B34DA6A3CE929D0E0E4736-00f067aa0ba902b7-01", secuencia({0x1, 0x2}));
  EXPECT_EQ(traza.trace_id, "00000000000000010000000000000002");
  EXPECT_EQ(traza.parent_id, "");
}

}  // namespace
