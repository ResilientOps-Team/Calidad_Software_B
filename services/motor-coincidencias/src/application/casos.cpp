#include "application/casos.hpp"

#include "domain/normalizador.hpp"

namespace motor::aplicacion {

std::vector<std::string> normalizar_lote(const std::vector<std::string>& valores) {
  std::vector<std::string> normalizados;
  normalizados.reserve(valores.size());
  for (const auto& valor : valores) {
    normalizados.push_back(dominio::normalizar(valor));
  }
  return normalizados;
}

Comparacion comparar(const dominio::RegistroPersona& a, const dominio::RegistroPersona& b) {
  const auto crudo = dominio::comparar(a, b);
  Comparacion publicado;
  publicado.total = dominio::redondear_score(crudo.total);
  publicado.nombres = dominio::redondear_score(crudo.nombres);
  publicado.apellido_paterno = dominio::redondear_score(crudo.apellido_paterno);
  if (crudo.apellido_materno) {
    publicado.apellido_materno = dominio::redondear_score(*crudo.apellido_materno);
  }
  return publicado;
}

// El dominio ya publica los scores redondeados y ordena pares y grupos.
dominio::ResultadoAgrupacion agrupar(const std::vector<dominio::RegistroPersona>& registros,
                                     double umbral) {
  return dominio::agrupar(registros, umbral);
}

}  // namespace motor::aplicacion
