#include "domain/comparador.hpp"

#include <cmath>

#include "domain/normalizador.hpp"
#include "domain/similitud.hpp"

namespace motor::dominio {

ResultadoComparacion comparar(const RegistroPersona& a, const RegistroPersona& b) {
  return comparar_normalizados(normalizar_registro(a), normalizar_registro(b));
}

RegistroNormalizado normalizar_registro(const RegistroPersona& registro) {
  RegistroNormalizado normalizado;
  normalizado.nombres = normalizar(registro.nombres);
  normalizado.apellido_paterno = normalizar(registro.apellido_paterno);
  if (registro.apellido_materno) {
    normalizado.apellido_materno = normalizar(*registro.apellido_materno);
  }
  return normalizado;
}

ResultadoComparacion comparar_normalizados(const RegistroNormalizado& a,
                                           const RegistroNormalizado& b) {
  ResultadoComparacion resultado;
  resultado.nombres = jaro_winkler(a.nombres, b.nombres);
  resultado.apellido_paterno = jaro_winkler(a.apellido_paterno, b.apellido_paterno);

  double suma = resultado.nombres + resultado.apellido_paterno;
  double comparables = 2.0;
  if (a.apellido_materno && b.apellido_materno) {
    resultado.apellido_materno = jaro_winkler(*a.apellido_materno, *b.apellido_materno);
    suma += *resultado.apellido_materno;
    comparables += 1.0;
  }
  resultado.total = suma / comparables;
  return resultado;
}

double redondear_score(double score) {
  return std::round(score * 10000.0) / 10000.0;
}

}  // namespace motor::dominio
