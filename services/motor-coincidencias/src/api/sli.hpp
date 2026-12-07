#pragma once

#include <array>
#include <cstddef>
#include <cstdint>
#include <mutex>
#include <string>

namespace motor::api {

// SLI del motor (MOT-19): tamaño de los lotes que /agrupar atendio, como
// histograma Prometheus `motor_agrupar_lote_registros`, con la etiqueta
// `service` del estandar (chassis/cross-cutting/metrics/ESTANDAR.md). La
// latencia de /agrupar ya la exporta el chasis en
// http_request_duration_seconds{route="/api/v1/agrupar"}.
//
// Limites en registros, no en segundos: el contrato admite hasta 10 000.
inline constexpr std::array<std::size_t, 7> kLimitesLote{1, 10, 100, 1000, 2000, 5000, 10000};

// Compartido entre los hilos del servidor: cada operacion toma un mutex,
// igual que ated::chasis::Metricas.
class HistogramaLote {
 public:
  explicit HistogramaLote(std::string servicio);

  // Un lote atendido (respuesta 200) con esa cantidad de registros.
  void observar(std::size_t registros);

  // Texto Prometheus 0.0.4 terminado en salto de linea. La serie existe desde
  // el arranque (todo en cero): asi Grafana ve la metrica aunque no haya lotes.
  std::string exponer() const;

 private:
  std::string servicio_;
  std::array<std::uint64_t, kLimitesLote.size()> por_limite_{};  // no acumulado
  std::uint64_t lotes_ = 0;
  std::uint64_t suma_registros_ = 0;
  mutable std::mutex mutex_;
};

}  // namespace motor::api
