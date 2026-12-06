#include "ated/chasis/salud.hpp"

#include <gtest/gtest.h>

#include <nlohmann/json.hpp>

#include <thread>
#include <vector>

namespace {

using ated::chasis::Disponibilidad;
using ated::chasis::Identidad;
using ated::chasis::preparacion;
using ated::chasis::salud;

const Identidad kMotor{"motor-coincidencias", "0.1.0", "centro"};

TEST(Salud, TipoDeContenidoJson) {
  EXPECT_EQ(ated::chasis::kTipoContenidoSalud, "application/json");
}

// El ejemplo "vivo" de /health en el contrato del motor (openapi.yaml).
TEST(Salud, HealthResponde200YUp) {
  const auto respuesta = salud(kMotor);
  EXPECT_EQ(respuesta.estado, 200);
  EXPECT_EQ(respuesta.cuerpo,
            R"({"status":"UP","service":"motor-coincidencias","version":"0.1.0","node":"centro"})");
}

TEST(Salud, DisponibilidadEmpiezaNoLista) {
  const Disponibilidad disponibilidad;
  EXPECT_FALSE(disponibilidad.lista());
}

TEST(Salud, ReadyMientrasArrancaResponde503YDown) {
  const Disponibilidad disponibilidad;
  const auto respuesta = preparacion(kMotor, disponibilidad);
  EXPECT_EQ(respuesta.estado, 503);
  EXPECT_EQ(respuesta.cuerpo,
            R"({"status":"DOWN","service":"motor-coincidencias","version":"0.1.0","node":"centro"})");
}

TEST(Salud, ReadyListaResponde200YUp) {
  Disponibilidad disponibilidad;
  disponibilidad.marcar_lista();
  const auto respuesta = preparacion(kMotor, disponibilidad);
  EXPECT_EQ(respuesta.estado, 200);
  EXPECT_EQ(nlohmann::json::parse(respuesta.cuerpo).at("status"), "UP");
}

// D9 del contrato: al recibir SIGTERM el motor vuelve a 503.
TEST(Salud, ReadyAlApagarseVuelveA503) {
  Disponibilidad disponibilidad;
  disponibilidad.marcar_lista();
  disponibilidad.marcar_no_lista();
  EXPECT_EQ(preparacion(kMotor, disponibilidad).estado, 503);
}

// Los valores vienen del entorno: el cuerpo debe seguir siendo JSON valido.
TEST(Salud, EscapaLosValoresDelEntorno) {
  const Identidad rara{"servicio\"con\\comillas", "0.1.0", "nodo\xFF"};
  const auto cuerpo = nlohmann::json::parse(salud(rara).cuerpo);
  EXPECT_EQ(cuerpo.at("service"), "servicio\"con\\comillas");
  EXPECT_EQ(cuerpo.at("node"), "nodo\xEF\xBF\xBD");  // byte invalido -> U+FFFD
}

// Un hilo cambia el estado mientras otros consultan /ready. Ejecutar tambien
// con -DCHASIS_TSAN=ON.
TEST(Salud, DisponibilidadEntreHilos) {
  Disponibilidad disponibilidad;
  std::vector<std::thread> lectores;
  for (int h = 0; h < 4; ++h) {
    lectores.emplace_back([&disponibilidad] {
      for (int i = 0; i < 1000; ++i) {
        const auto estado = preparacion(kMotor, disponibilidad).estado;
        EXPECT_TRUE(estado == 200 || estado == 503) << estado;
      }
    });
  }
  for (int i = 0; i < 1000; ++i) {
    disponibilidad.marcar_lista();
    disponibilidad.marcar_no_lista();
  }
  disponibilidad.marcar_lista();
  for (auto& lector : lectores) {
    lector.join();
  }
  EXPECT_TRUE(disponibilidad.lista());
}

}  // namespace
