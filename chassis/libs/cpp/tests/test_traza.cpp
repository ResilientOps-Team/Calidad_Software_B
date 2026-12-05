#include "ated/chasis/traza.hpp"

#include <gtest/gtest.h>

#include <string>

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

}  // namespace
