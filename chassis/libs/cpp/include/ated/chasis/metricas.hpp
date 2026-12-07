#pragma once

#include <array>
#include <cstdint>
#include <map>
#include <mutex>
#include <string>
#include <string_view>
#include <utility>
#include <vector>

namespace ated::chasis {

// Metricas del chasis (chassis/cross-cutting/metrics/ESTANDAR.md) en el formato
// de texto de Prometheus 0.0.4:
// - http_requests_total (contador)
// - http_request_duration_seconds (histograma)
// ambas con las etiquetas service, route y status.

// Content-Type exacto: desde Prometheus 3 la recoleccion falla si no es valido.
inline constexpr std::string_view kTipoContenidoMetricas = "text/plain; version=0.0.4";

// Limites por defecto de los clientes oficiales de Prometheus mas 0.3 y 2:
// el SLO es p95 <= 300 ms y el timeout del cliente, 2 s. Sin esos limites el
// p95 sale interpolado dentro de un bucket mas ancho.
// constexpr: sin inicializacion dinamica de un global (CERT ERR58-CPP).
inline constexpr std::array<double, 13> kLimitesPorDefecto{0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.3,
                                                          0.5,   1,    2,     2.5,  5,   10};

// Escapa un valor de etiqueta: barra invertida, comillas y salto de linea.
std::string escapar_etiqueta(std::string_view valor);

// Registro compartido por todos los hilos del servidor: cada operacion toma un
// mutex (riesgo M4 del motor).
class Metricas {
 public:
  explicit Metricas(std::string servicio,
                    std::vector<double> limites = std::vector<double>(kLimitesPorDefecto.begin(),
                                                                      kLimitesPorDefecto.end()));

  // Una peticion atendida. `ruta` es la plantilla de la ruta, no la URL real.
  void registrar(std::string_view ruta, int estado, double segundos);

  // Texto completo para GET /metrics, terminado en salto de linea.
  std::string exponer() const;

 private:
  struct Serie {
    std::uint64_t peticiones = 0;
    std::vector<std::uint64_t> por_limite;  // no acumulado: un contador por limite
    double suma_segundos = 0;
  };

  std::string servicio_;
  std::vector<double> limites_;
  std::map<std::pair<std::string, int>, Serie> series_;  // ordenado: salida estable
  mutable std::mutex mutex_;
};

}  // namespace ated::chasis
