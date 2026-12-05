#include "ated/chasis/metricas.hpp"

#include <gtest/gtest.h>

#include <algorithm>
#include <string>
#include <thread>
#include <vector>

namespace {

using ated::chasis::escapar_etiqueta;
using ated::chasis::kLimitesPorDefecto;
using ated::chasis::Metricas;

TEST(EscaparEtiqueta, BarraComillasYSaltoDeLinea) {
  EXPECT_EQ(escapar_etiqueta("a\\b\"c\nd"), "a\\\\b\\\"c\\nd");
  EXPECT_EQ(escapar_etiqueta("/api/v1/agrupar"), "/api/v1/agrupar");
}

TEST(Metricas, TipoDeContenidoDelFormato004) {
  EXPECT_EQ(ated::chasis::kTipoContenidoMetricas, "text/plain; version=0.0.4");
}

TEST(Metricas, LimitesPorDefectoIncluyen03Y2EnOrdenCreciente) {
  EXPECT_NE(std::find(kLimitesPorDefecto.begin(), kLimitesPorDefecto.end(), 0.3),
            kLimitesPorDefecto.end());
  EXPECT_NE(std::find(kLimitesPorDefecto.begin(), kLimitesPorDefecto.end(), 2.0),
            kLimitesPorDefecto.end());
  EXPECT_TRUE(std::is_sorted(kLimitesPorDefecto.begin(), kLimitesPorDefecto.end()));
}

TEST(Metricas, SinPeticionesSoloDeclaraLasDosMetricas) {
  const Metricas metricas("motor-coincidencias");
  EXPECT_EQ(metricas.exponer(),
            "# HELP http_requests_total Peticiones HTTP atendidas.\n"
            "# TYPE http_requests_total counter\n"
            "# HELP http_request_duration_seconds Duración de las peticiones HTTP.\n"
            "# TYPE http_request_duration_seconds histogram\n");
}

// Buckets acumulados, limite inclusivo (le = "menor o igual"), +Inf igual a
// _count, series ordenadas por ruta y estado y ultima linea con salto.
TEST(Metricas, ExposicionCompletaConDosSeries) {
  Metricas metricas("motor-coincidencias", {0.3, 2});
  metricas.registrar("/api/v1/comparar", 200, 0.2);
  metricas.registrar("/api/v1/comparar", 200, 0.3);
  metricas.registrar("/api/v1/comparar", 200, 1.5);
  metricas.registrar("/api/v1/comparar", 200, 3.0);
  metricas.registrar("/api/v1/agrupar", 422, 0.01);

  const std::string agrupar =
      "service=\"motor-coincidencias\",route=\"/api/v1/agrupar\",status=\"422\"";
  const std::string comparar =
      "service=\"motor-coincidencias\",route=\"/api/v1/comparar\",status=\"200\"";
  EXPECT_EQ(metricas.exponer(),
            "# HELP http_requests_total Peticiones HTTP atendidas.\n"
            "# TYPE http_requests_total counter\n"
            "http_requests_total{" + agrupar + "} 1\n"
            "http_requests_total{" + comparar + "} 4\n"
            "# HELP http_request_duration_seconds Duración de las peticiones HTTP.\n"
            "# TYPE http_request_duration_seconds histogram\n"
            "http_request_duration_seconds_bucket{" + agrupar + ",le=\"0.3\"} 1\n"
            "http_request_duration_seconds_bucket{" + agrupar + ",le=\"2\"} 1\n"
            "http_request_duration_seconds_bucket{" + agrupar + ",le=\"+Inf\"} 1\n"
            "http_request_duration_seconds_sum{" + agrupar + "} 0.01\n"
            "http_request_duration_seconds_count{" + agrupar + "} 1\n"
            "http_request_duration_seconds_bucket{" + comparar + ",le=\"0.3\"} 2\n"
            "http_request_duration_seconds_bucket{" + comparar + ",le=\"2\"} 3\n"
            "http_request_duration_seconds_bucket{" + comparar + ",le=\"+Inf\"} 4\n"
            "http_request_duration_seconds_sum{" + comparar + "} 5\n"
            "http_request_duration_seconds_count{" + comparar + "} 4\n");
}

TEST(Metricas, EscapaLaRutaEnLaEtiqueta) {
  Metricas metricas("motor-coincidencias", {1});
  metricas.registrar("/raro\"ruta", 404, 0.1);
  EXPECT_NE(metricas.exponer().find("route=\"/raro\\\"ruta\""), std::string::npos)
      << metricas.exponer();
}

// Riesgo M4: un registro compartido entre los hilos del servidor. Ejecutar
// tambien con -DCHASIS_TSAN=ON.
TEST(Metricas, VariosHilosNoPierdenPeticiones) {
  constexpr int kHilos = 8;
  constexpr int kPorHilo = 1000;
  Metricas metricas("motor-coincidencias", {0.3});
  std::vector<std::thread> hilos;
  for (int h = 0; h < kHilos; ++h) {
    hilos.emplace_back([&metricas] {
      for (int i = 0; i < kPorHilo; ++i) {
        metricas.registrar("/api/v1/comparar", 200, 0.1);
        if (i % 100 == 0) {
          (void)metricas.exponer();  // /metrics mientras se registran peticiones
        }
      }
    });
  }
  for (auto& hilo : hilos) {
    hilo.join();
  }
  const auto texto = metricas.exponer();
  EXPECT_NE(texto.find("route=\"/api/v1/comparar\",status=\"200\"} 8000\n"), std::string::npos)
      << texto;
  EXPECT_NE(texto.find("le=\"+Inf\"} 8000\n"), std::string::npos) << texto;
}

}  // namespace
