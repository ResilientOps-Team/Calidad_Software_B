#include "domain/normalizador.hpp"

#include <algorithm>
#include <cctype>
#include <string>
#include <string_view>
#include <vector>

namespace motor::dominio {
namespace {

// Las letras acentuadas del alfabeto espanol en UTF-8 ocupan dos bytes
// (0xC3 + sufijo). Tabla explicita en vez de iterar char por char o traer
// ICU: el dominio son nombres en espanol, no texto Unicode arbitrario.
std::string mapear_acentuada(unsigned char sufijo) {
  switch (sufijo) {
    case 0x81: case 0xA1: return "A";             // Á á
    case 0x89: case 0xA9: return "E";             // É é
    case 0x8D: case 0xAD: return "I";             // Í í
    case 0x93: case 0xB3: return "O";             // Ó ó
    case 0x9A: case 0xBA:                         // Ú ú
    case 0x9C: case 0xBC: return "U";             // Ü ü
    case 0x91: case 0xB1: return "\xC3\x91";      // Ñ ñ se conserva como Ñ
    default:
      return std::string{'\xC3', static_cast<char>(sufijo)};
  }
}

bool es_espacio(unsigned char c) {
  return c == ' ' || c == '\t' || c == '\n' || c == '\r';
}

std::vector<std::string> tokenizar_en_mayusculas(std::string_view nombre) {
  std::vector<std::string> tokens;
  std::string actual;
  for (std::size_t i = 0; i < nombre.size(); ++i) {
    const auto c = static_cast<unsigned char>(nombre[i]);
    if (es_espacio(c)) {
      if (!actual.empty()) {
        tokens.push_back(std::move(actual));
        actual.clear();
      }
    } else if (c == 0xC3 && i + 1 < nombre.size()) {
      actual += mapear_acentuada(static_cast<unsigned char>(nombre[i + 1]));
      ++i;
    } else {
      actual += static_cast<char>(std::toupper(c));
    }
  }
  if (!actual.empty()) {
    tokens.push_back(std::move(actual));
  }
  return tokens;
}

struct Particula {
  std::string_view pegada;
  std::string_view primera;
  std::string_view segunda;
};

constexpr Particula kParticulas[] = {
    {"DELA", "DE", "LA"},
    {"DELAS", "DE", "LAS"},
    {"DELOS", "DE", "LOS"},
};

std::vector<std::string> expandir_particulas(std::vector<std::string> tokens) {
  std::vector<std::string> resultado;
  resultado.reserve(tokens.size());
  for (auto& token : tokens) {
    const auto* particula =
        std::find_if(std::begin(kParticulas), std::end(kParticulas),
                     [&token](const Particula& p) { return token == p.pegada; });
    if (particula != std::end(kParticulas)) {
      resultado.emplace_back(particula->primera);
      resultado.emplace_back(particula->segunda);
    } else {
      resultado.push_back(std::move(token));
    }
  }
  return resultado;
}

}  // namespace

std::string normalizar(std::string_view nombre) {
  const auto tokens = expandir_particulas(tokenizar_en_mayusculas(nombre));
  std::string resultado;
  for (const auto& token : tokens) {
    if (!resultado.empty()) {
      resultado += ' ';
    }
    resultado += token;
  }
  return resultado;
}

}  // namespace motor::dominio
