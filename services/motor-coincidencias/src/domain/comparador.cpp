#include "domain/comparador.hpp"

#include <cmath>

#include "domain/normalizador.hpp"
#include "domain/similitud.hpp"

namespace motor::dominio {
namespace {

double similitud_normalizada(const std::string& a, const std::string& b) {
  return jaro_winkler(normalizar(a), normalizar(b));
}

}  // namespace

ResultadoComparacion comparar(const RegistroPersona& a, const RegistroPersona& b) {
  ResultadoComparacion resultado;
  resultado.nombres = similitud_normalizada(a.nombres, b.nombres);
  resultado.apellido_paterno =
      similitud_normalizada(a.apellido_paterno, b.apellido_paterno);

  double suma = resultado.nombres + resultado.apellido_paterno;
  double comparables = 2.0;
  if (a.apellido_materno && b.apellido_materno) {
    resultado.apellido_materno =
        similitud_normalizada(*a.apellido_materno, *b.apellido_materno);
    suma += *resultado.apellido_materno;
    comparables += 1.0;
  }
  resultado.total = suma / comparables;
  return resultado;
}

RegistroNormalizado normalizar_registro(const RegistroPersona&) { return {}; }

ResultadoComparacion comparar_normalizados(const RegistroNormalizado&,
                                           const RegistroNormalizado&) {
  return {};
}

double redondear_score(double score) {
  return std::round(score * 10000.0) / 10000.0;
}

}  // namespace motor::dominio
