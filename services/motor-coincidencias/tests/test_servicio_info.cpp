#include <gtest/gtest.h>

#include "domain/servicio_info.hpp"

namespace {

TEST(ServicioInfo, ExponeNombreDelServicio) {
  EXPECT_EQ(motor::dominio::nombre_servicio(), "motor-coincidencias");
}

TEST(ServicioInfo, ExponeVersionSemantica) {
  EXPECT_EQ(motor::dominio::version_servicio(), "0.1.0");
}

}  // namespace
