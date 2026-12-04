#include "domain/similitud.hpp"

#include <algorithm>
#include <cstddef>
#include <string_view>
#include <vector>

namespace motor::dominio {
namespace {

// Jaro clasico: coincidencias dentro de una ventana de max(|a|,|b|)/2 - 1
// posiciones y transposiciones contadas a pares.
double jaro(std::string_view a, std::string_view b) {
  const std::size_t mayor = std::max(a.size(), b.size());
  const std::size_t ventana = mayor / 2 > 0 ? mayor / 2 - 1 : 0;

  std::vector<bool> usado_a(a.size(), false);
  std::vector<bool> usado_b(b.size(), false);
  std::size_t coincidencias = 0;
  for (std::size_t i = 0; i < a.size(); ++i) {
    const std::size_t desde = i > ventana ? i - ventana : 0;
    const std::size_t hasta = std::min(b.size(), i + ventana + 1);
    for (std::size_t j = desde; j < hasta; ++j) {
      if (!usado_b[j] && a[i] == b[j]) {
        usado_a[i] = true;
        usado_b[j] = true;
        ++coincidencias;
        break;
      }
    }
  }
  if (coincidencias == 0) {
    return 0.0;
  }

  std::size_t desordenadas = 0;
  std::size_t j = 0;
  for (std::size_t i = 0; i < a.size(); ++i) {
    if (!usado_a[i]) {
      continue;
    }
    while (!usado_b[j]) {
      ++j;
    }
    if (a[i] != b[j]) {
      ++desordenadas;
    }
    ++j;
  }

  const auto m = static_cast<double>(coincidencias);
  const auto largo_a = static_cast<double>(a.size());
  const auto largo_b = static_cast<double>(b.size());
  const double transposiciones = static_cast<double>(desordenadas) / 2.0;
  return (m / largo_a + m / largo_b + (m - transposiciones) / m) / 3.0;
}

}  // namespace

double jaro_winkler(std::string_view a, std::string_view b) {
  if (a.empty() && b.empty()) {
    return 1.0;
  }
  if (a.empty() || b.empty()) {
    return 0.0;
  }

  const double base = jaro(a, b);

  constexpr double kPesoPrefijo = 0.1;
  constexpr std::size_t kMaxPrefijo = 4;
  std::size_t prefijo = 0;
  while (prefijo < kMaxPrefijo && prefijo < a.size() && prefijo < b.size() &&
         a[prefijo] == b[prefijo]) {
    ++prefijo;
  }

  return base + static_cast<double>(prefijo) * kPesoPrefijo * (1.0 - base);
}

}  // namespace motor::dominio
