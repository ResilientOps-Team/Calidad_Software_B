#include "ated/chasis/metricas.hpp"

#include <algorithm>
#include <charconv>
#include <system_error>

namespace ated::chasis {

namespace {

// Representacion mas corta que se lee de vuelta exacta: 0.3 -> "0.3", 5.0 -> "5".
std::string numero(double valor) {
  char texto[32];
  const auto [fin, error] = std::to_chars(texto, texto + sizeof texto, valor);
  return error == std::errc{} ? std::string(texto, fin) : std::string("NaN");
}

}  // namespace

std::string escapar_etiqueta(std::string_view valor) {
  std::string resultado;
  resultado.reserve(valor.size());
  for (const char c : valor) {
    switch (c) {
      case '\\': resultado += "\\\\"; break;
      case '"': resultado += "\\\""; break;
      case '\n': resultado += "\\n"; break;
      default: resultado += c;
    }
  }
  return resultado;
}

Metricas::Metricas(std::string servicio, std::vector<double> limites)
    : servicio_(std::move(servicio)), limites_(std::move(limites)) {}

void Metricas::registrar(std::string_view ruta, int estado, double segundos) {
  const std::lock_guard<std::mutex> bloqueo(mutex_);
  auto& serie = series_[{std::string(ruta), estado}];
  if (serie.por_limite.empty()) {
    serie.por_limite.resize(limites_.size());
  }
  ++serie.peticiones;
  serie.suma_segundos += segundos;
  // Primer limite >= segundos: "le" es "menor o igual".
  const auto limite = std::lower_bound(limites_.begin(), limites_.end(), segundos);
  if (limite != limites_.end()) {
    ++serie.por_limite[static_cast<std::size_t>(limite - limites_.begin())];
  }
}

std::string Metricas::exponer() const {
  const std::lock_guard<std::mutex> bloqueo(mutex_);
  const auto servicio = escapar_etiqueta(servicio_);

  std::string texto =
      "# HELP http_requests_total Peticiones HTTP atendidas.\n"
      "# TYPE http_requests_total counter\n";
  for (const auto& [clave, serie] : series_) {
    texto += "http_requests_total{service=\"" + servicio + "\",route=\"" +
             escapar_etiqueta(clave.first) + "\",status=\"" + std::to_string(clave.second) +
             "\"} " + std::to_string(serie.peticiones) + "\n";
  }

  texto +=
      "# HELP http_request_duration_seconds Duración de las peticiones HTTP.\n"
      "# TYPE http_request_duration_seconds histogram\n";
  for (const auto& [clave, serie] : series_) {
    const auto etiquetas = "service=\"" + servicio + "\",route=\"" +
                           escapar_etiqueta(clave.first) + "\",status=\"" +
                           std::to_string(clave.second) + "\"";
    // Los buckets de Prometheus son acumulados y van en orden creciente de le.
    std::uint64_t acumulado = 0;
    for (std::size_t i = 0; i < limites_.size(); ++i) {
      acumulado += serie.por_limite[i];
      texto += "http_request_duration_seconds_bucket{" + etiquetas + ",le=\"" +
               numero(limites_[i]) + "\"} " + std::to_string(acumulado) + "\n";
    }
    texto += "http_request_duration_seconds_bucket{" + etiquetas + ",le=\"+Inf\"} " +
             std::to_string(serie.peticiones) + "\n";
    texto += "http_request_duration_seconds_sum{" + etiquetas + "} " +
             numero(serie.suma_segundos) + "\n";
    texto += "http_request_duration_seconds_count{" + etiquetas + "} " +
             std::to_string(serie.peticiones) + "\n";
  }
  return texto;
}

}  // namespace ated::chasis
