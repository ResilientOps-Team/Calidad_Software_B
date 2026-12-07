#include <gtest/gtest.h>

#include <regex>
#include <string>

#include "domain/servicio_info.hpp"

namespace {

TEST(ServicioInfo, ExponeNombreDelServicio) {
  EXPECT_EQ(motor::dominio::nombre_servicio(), "motor-coincidencias");
}

// La versión la fija release-please en project(VERSION) de CMakeLists.txt; la prueba compara con
// ese mismo valor y comprueba que tenga la forma MAYOR.MENOR.PARCHE.
TEST(ServicioInfo, ExponeVersionSemantica) {
  EXPECT_EQ(motor::dominio::version_servicio(), MOTOR_VERSION_ESPERADA);
  EXPECT_TRUE(std::regex_match(std::string(motor::dominio::version_servicio()),
                               std::regex(R"(\d+\.\d+\.\d+)")));
}

}  // namespace
