#include "domain/similitud.hpp"

#include <algorithm>
#include <cstddef>
#include <string>
#include <string_view>
#include <vector>

namespace motor::dominio {
namespace {

// Decodifica UTF-8 a code points para que una letra multibyte (Ñ) pese como
// una sola letra en la comparacion. Un byte invalido o una secuencia
// truncada se emiten tal cual como code point propio: la funcion es total y
// la validacion estricta de entrada es responsabilidad de la capa API.
std::u32string decodificar_utf8(std::string_view texto) {
  std::u32string resultado;
  resultado.reserve(texto.size());
  for (std::size_t i = 0; i < texto.size();) {
    const auto lider = static_cast<unsigned char>(texto[i]);
    const std::size_t continuaciones =
        lider >= 0xF0 ? 3 : lider >= 0xE0 ? 2 : lider >= 0xC0 ? 1 : 0;
    if (continuaciones == 0 || i + continuaciones >= texto.size()) {
      resultado.push_back(lider);
      ++i;
      continue;
    }
    char32_t punto = lider & (0x3F >> continuaciones);
    bool valida = true;
    for (std::size_t k = 1; k <= continuaciones; ++k) {
      const auto byte = static_cast<unsigned char>(texto[i + k]);
      if ((byte & 0xC0) != 0x80) {
        valida = false;
        break;
      }
      punto = (punto << 6) | (byte & 0x3F);
    }
    if (!valida) {
      resultado.push_back(lider);
      ++i;
      continue;
    }
    resultado.push_back(punto);
    i += continuaciones + 1;
  }
  return resultado;
}

// Jaro clasico: coincidencias dentro de una ventana de max(|a|,|b|)/2 - 1
// posiciones y transposiciones contadas a pares.
double jaro(std::u32string_view a, std::u32string_view b) {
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
  // strcmp95: la mitad truncada, no la mitad exacta (3 desajustes -> 1).
  // NOLINTNEXTLINE(bugprone-integer-division): truncar es intencional.
  const auto transposiciones = static_cast<double>(desordenadas / 2);
  return (m / largo_a + m / largo_b + (m - transposiciones) / m) / 3.0;
}

}  // namespace

std::size_t levenshtein(std::string_view a, std::string_view b) {
  const std::u32string puntos_a = decodificar_utf8(a);
  const std::u32string puntos_b = decodificar_utf8(b);

  // Programacion dinamica con dos filas: fila[j] = distancia entre los
  // primeros i puntos de a y los primeros j puntos de b.
  std::vector<std::size_t> fila(puntos_b.size() + 1);
  for (std::size_t j = 0; j <= puntos_b.size(); ++j) {
    fila[j] = j;
  }
  for (std::size_t i = 1; i <= puntos_a.size(); ++i) {
    std::size_t diagonal = fila[0];
    fila[0] = i;
    for (std::size_t j = 1; j <= puntos_b.size(); ++j) {
      const std::size_t anterior = fila[j];
      const std::size_t sustitucion =
          diagonal + (puntos_a[i - 1] == puntos_b[j - 1] ? 0 : 1);
      fila[j] = std::min({fila[j] + 1, fila[j - 1] + 1, sustitucion});
      diagonal = anterior;
    }
  }
  return fila[puntos_b.size()];
}

double jaro_winkler(std::string_view a, std::string_view b) {
  if (a.empty() && b.empty()) {
    return 1.0;
  }
  if (a.empty() || b.empty()) {
    return 0.0;
  }

  const std::u32string puntos_a = decodificar_utf8(a);
  const std::u32string puntos_b = decodificar_utf8(b);
  const double base = jaro(puntos_a, puntos_b);

  // strcmp95: el bono de prefijo solo se aplica si el Jaro base supera 0.7
  // (boost threshold de Winkler); igual que rapidfuzz y jellyfish.
  constexpr double kUmbralDeBono = 0.7;
  if (base <= kUmbralDeBono) {
    return base;
  }

  constexpr double kPesoPrefijo = 0.1;
  constexpr std::size_t kMaxPrefijo = 4;
  std::size_t prefijo = 0;
  while (prefijo < kMaxPrefijo && prefijo < puntos_a.size() &&
         prefijo < puntos_b.size() && puntos_a[prefijo] == puntos_b[prefijo]) {
    ++prefijo;
  }

  return base + static_cast<double>(prefijo) * kPesoPrefijo * (1.0 - base);
}

}  // namespace motor::dominio
