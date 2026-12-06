#include "api/sli.hpp"

#include "ated/chasis/metricas.hpp"

namespace motor::api {

HistogramaLote::HistogramaLote(std::string servicio) : servicio_(std::move(servicio)) {}

void HistogramaLote::observar(std::size_t registros) {
  const std::lock_guard<std::mutex> bloqueo(mutex_);
  for (std::size_t i = 0; i < kLimitesLote.size(); ++i) {
    if (registros <= kLimitesLote[i]) {
      ++por_limite_[i];
      break;  // no acumulado: exponer() suma los buckets en orden
    }
  }
  ++lotes_;
  suma_registros_ += registros;
}

std::string HistogramaLote::exponer() const {
  const std::lock_guard<std::mutex> bloqueo(mutex_);
  const auto etiquetas = "service=\"" + ated::chasis::escapar_etiqueta(servicio_) + "\"";

  std::string texto =
      "# HELP motor_agrupar_lote_registros Registros por lote atendido de /agrupar.\n"
      "# TYPE motor_agrupar_lote_registros histogram\n";
  std::uint64_t acumulado = 0;
  for (std::size_t i = 0; i < kLimitesLote.size(); ++i) {
    acumulado += por_limite_[i];
    texto += "motor_agrupar_lote_registros_bucket{" + etiquetas + ",le=\"" +
             std::to_string(kLimitesLote[i]) + "\"} " + std::to_string(acumulado) + "\n";
  }
  texto += "motor_agrupar_lote_registros_bucket{" + etiquetas + ",le=\"+Inf\"} " +
           std::to_string(lotes_) + "\n";
  texto += "motor_agrupar_lote_registros_sum{" + etiquetas + "} " +
           std::to_string(suma_registros_) + "\n";
  texto += "motor_agrupar_lote_registros_count{" + etiquetas + "} " + std::to_string(lotes_) +
           "\n";
  return texto;
}

}  // namespace motor::api
