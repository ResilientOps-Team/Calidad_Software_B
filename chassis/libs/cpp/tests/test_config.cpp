#include "ated/chasis/config.hpp"

#include <gtest/gtest.h>

#include <cstdlib>
#include <map>
#include <string>

namespace {

using ated::chasis::Config;
using ated::chasis::ErrorDeConfig;
using ated::chasis::LectorEntorno;
using ated::chasis::leer_config;

// Entorno falso: solo existen las variables del mapa.
LectorEntorno entorno(std::map<std::string, std::string> variables) {
  return [variables = std::move(variables)](const std::string& nombre) -> std::optional<std::string> {
    const auto it = variables.find(nombre);
    if (it == variables.end()) {
      return std::nullopt;
    }
    return it->second;
  };
}

Config leer(std::map<std::string, std::string> variables) {
  return leer_config("motor-coincidencias", "0.1.0", 8082, entorno(std::move(variables)));
}

TEST(Config, SinVariablesUsaLosValoresPorDefecto) {
  const auto config = leer({});
  EXPECT_EQ(config.identidad.servicio, "motor-coincidencias");
  EXPECT_EQ(config.identidad.version, "0.1.0");
  EXPECT_EQ(config.identidad.nodo, "local");
  EXPECT_EQ(config.puerto, 8082);
}

TEST(Config, LeeLasVariablesAted) {
  const auto config =
      leer({{"ATED_SERVICE_NAME", "otro"}, {"ATED_NODO", "centro"}, {"ATED_PORT", "9000"}});
  EXPECT_EQ(config.identidad.servicio, "otro");
  EXPECT_EQ(config.identidad.nodo, "centro");
  EXPECT_EQ(config.puerto, 9000);
  EXPECT_EQ(config.identidad.version, "0.1.0");  // la version no sale del entorno
}

// Compose puede dejar una variable definida pero vacia (`ATED_NODO=`).
TEST(Config, VariableVaciaCuentaComoAusente) {
  const auto config = leer({{"ATED_SERVICE_NAME", ""}, {"ATED_NODO", ""}, {"ATED_PORT", ""}});
  EXPECT_EQ(config.identidad.servicio, "motor-coincidencias");
  EXPECT_EQ(config.identidad.nodo, "local");
  EXPECT_EQ(config.puerto, 8082);
}

TEST(Config, PuertoEnLosLimitesDelRango) {
  EXPECT_EQ(leer({{"ATED_PORT", "1"}}).puerto, 1);
  EXPECT_EQ(leer({{"ATED_PORT", "65535"}}).puerto, 65535);
}

struct PuertoMalo {
  const char* nombre;
  const char* valor;
};

class PuertoInvalido : public testing::TestWithParam<PuertoMalo> {};

TEST_P(PuertoInvalido, FallaAlArrancar) {
  EXPECT_THROW(leer({{"ATED_PORT", GetParam().valor}}), ErrorDeConfig);
}

INSTANTIATE_TEST_SUITE_P(
    Config, PuertoInvalido,
    testing::Values(PuertoMalo{"Letras", "abc"}, PuertoMalo{"LetraAlFinal", "80a"},
                    PuertoMalo{"EspacioAntes", " 80"}, PuertoMalo{"EspacioDespues", "80 "},
                    PuertoMalo{"SignoMas", "+80"}, PuertoMalo{"Negativo", "-1"},
                    PuertoMalo{"Cero", "0"}, PuertoMalo{"Decimal", "8.0"},
                    PuertoMalo{"MayorQue65535", "65536"},
                    PuertoMalo{"NoCabeEn64Bits", "99999999999999999999"}),
    [](const testing::TestParamInfo<PuertoMalo>& info) { return std::string(info.param.nombre); });

TEST(Config, ElErrorNombraLaVariableYElValor) {
  try {
    leer({{"ATED_PORT", "80a"}});
    FAIL() << "se esperaba ErrorDeConfig";
  } catch (const ErrorDeConfig& error) {
    const std::string mensaje = error.what();
    EXPECT_NE(mensaje.find("ATED_PORT"), std::string::npos) << mensaje;
    EXPECT_NE(mensaje.find("80a"), std::string::npos) << mensaje;
  }
}

TEST(Config, EntornoDelSistemaLeeElProceso) {
  const auto lector = ated::chasis::entorno_del_sistema();
  ::setenv("ATED_CHASIS_PRUEBA", "valor", 1);
  EXPECT_EQ(lector("ATED_CHASIS_PRUEBA"), "valor");
  ::unsetenv("ATED_CHASIS_PRUEBA");
  EXPECT_EQ(lector("ATED_CHASIS_PRUEBA"), std::nullopt);
}

}  // namespace
