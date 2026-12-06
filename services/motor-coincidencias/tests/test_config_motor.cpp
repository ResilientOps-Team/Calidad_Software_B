#include <gtest/gtest.h>

#include <map>
#include <optional>
#include <string>

#include "api/config_motor.hpp"
#include "domain/servicio_info.hpp"

namespace {

using motor::api::leer_config_motor;

// Entorno falso: solo existen las variables del mapa.
ated::chasis::LectorEntorno entorno(std::map<std::string, std::string> variables) {
  return [variables = std::move(variables)](const std::string& nombre) -> std::optional<std::string> {
    const auto it = variables.find(nombre);
    if (it == variables.end()) {
      return std::nullopt;
    }
    return it->second;
  };
}

TEST(ConfigMotor, SinVariablesEscuchaEnElPuertoDeDockerCompose) {
  EXPECT_EQ(leer_config_motor(entorno({})).puerto, 8082);
}

TEST(ConfigMotor, SinVariablesSeIdentificaComoSuCarpeta) {
  const auto identidad = leer_config_motor(entorno({})).identidad;
  EXPECT_EQ(identidad.servicio, "motor-coincidencias");
  EXPECT_EQ(identidad.version, motor::dominio::version_servicio());
}

TEST(ConfigMotor, LeeLasVariablesAted) {
  const auto config = leer_config_motor(
      entorno({{"ATED_PORT", "9000"}, {"ATED_NODO", "centro"}}));
  EXPECT_EQ(config.puerto, 9000);
  EXPECT_EQ(config.identidad.nodo, "centro");
}

}  // namespace
