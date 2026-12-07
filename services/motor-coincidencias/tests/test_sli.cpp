#include "api/sli.hpp"

#include <gtest/gtest.h>

#include <string>
#include <thread>
#include <vector>

namespace {

using motor::api::HistogramaLote;

// El texto contiene la linea exacta (con su salto final): evita que un prefijo
// comun de otra serie cuente como coincidencia.
bool contiene_linea(const std::string& texto, const std::string& linea) {
  return texto.find(linea + "\n") != std::string::npos;
}

TEST(HistogramaLote, DeclaraElTipoYLaSerieDesdeElArranque) {
  const HistogramaLote sli("motor-coincidencias");
  const auto texto = sli.exponer();
  EXPECT_TRUE(contiene_linea(texto, "# TYPE motor_agrupar_lote_registros histogram")) << texto;
  EXPECT_TRUE(contiene_linea(
      texto, "motor_agrupar_lote_registros_count{service=\"motor-coincidencias\"} 0"))
      << texto;
  EXPECT_TRUE(contiene_linea(
      texto, "motor_agrupar_lote_registros_sum{service=\"motor-coincidencias\"} 0"))
      << texto;
  EXPECT_TRUE(contiene_linea(
      texto,
      "motor_agrupar_lote_registros_bucket{service=\"motor-coincidencias\",le=\"+Inf\"} 0"))
      << texto;
  EXPECT_TRUE(texto.ends_with('\n'));
}

TEST(HistogramaLote, AcumulaLosBucketsYElLimiteEsInclusivo) {
  HistogramaLote sli("motor-coincidencias");
  sli.observar(3);      // cae en le="10"
  sli.observar(10);     // le es inclusivo: tambien en le="10"
  sli.observar(10000);  // justo en el ultimo limite
  const auto texto = sli.exponer();
  const std::string etiquetas = "service=\"motor-coincidencias\"";
  EXPECT_TRUE(contiene_linea(
      texto, "motor_agrupar_lote_registros_bucket{" + etiquetas + ",le=\"1\"} 0"))
      << texto;
  EXPECT_TRUE(contiene_linea(
      texto, "motor_agrupar_lote_registros_bucket{" + etiquetas + ",le=\"10\"} 2"))
      << texto;
  EXPECT_TRUE(contiene_linea(
      texto, "motor_agrupar_lote_registros_bucket{" + etiquetas + ",le=\"5000\"} 2"))
      << texto;
  EXPECT_TRUE(contiene_linea(
      texto, "motor_agrupar_lote_registros_bucket{" + etiquetas + ",le=\"10000\"} 3"))
      << texto;
  EXPECT_TRUE(contiene_linea(
      texto, "motor_agrupar_lote_registros_bucket{" + etiquetas + ",le=\"+Inf\"} 3"))
      << texto;
  EXPECT_TRUE(contiene_linea(texto, "motor_agrupar_lote_registros_sum{" + etiquetas + "} 10013"))
      << texto;
  EXPECT_TRUE(contiene_linea(texto, "motor_agrupar_lote_registros_count{" + etiquetas + "} 3"))
      << texto;
}

TEST(HistogramaLote, EscapaLasComillasDelServicio) {
  const HistogramaLote sli("con\"comilla");
  EXPECT_NE(sli.exponer().find("service=\"con\\\"comilla\""), std::string::npos);
}

// El registro es compartido por los hilos del servidor (riesgo M4): las
// observaciones concurrentes no se pierden. Con TSan ademas delata un data race.
TEST(HistogramaLote, CuentaBienConVariosHilos) {
  HistogramaLote sli("motor-coincidencias");
  constexpr int kHilos = 8;
  constexpr int kPorHilo = 1000;
  std::vector<std::thread> hilos;
  hilos.reserve(kHilos);
  for (int h = 0; h < kHilos; ++h) {
    hilos.emplace_back([&sli] {
      for (int i = 0; i < kPorHilo; ++i) {
        sli.observar(500);
      }
    });
  }
  for (auto& hilo : hilos) {
    hilo.join();
  }
  const auto texto = sli.exponer();
  EXPECT_TRUE(contiene_linea(texto,
                             "motor_agrupar_lote_registros_count{service=\"motor-coincidencias\"} " +
                                 std::to_string(kHilos * kPorHilo)))
      << texto;
}

}  // namespace
