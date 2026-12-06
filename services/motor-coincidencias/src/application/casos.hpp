#pragma once

#include <optional>
#include <string>
#include <string_view>
#include <vector>

#include "domain/agrupador.hpp"
#include "domain/comparador.hpp"

namespace motor::aplicacion {

// Identificador de la formula del score que publican /comparar y /agrupar.
// Cambia solo si cambia la formula (contrato, esquema Algoritmo).
inline constexpr std::string_view kAlgoritmo = "jw-ponderado-1";

// /normalizar: un valor normalizado por cada valor de entrada, en el mismo orden.
std::vector<std::string> normalizar_lote(const std::vector<std::string>& valores);

// /comparar: scores redondeados a 4 decimales, como los publica el contrato.
// `total` es el mismo `score` que da agrupar para ese par.
struct Comparacion {
  double total = 0.0;
  double nombres = 0.0;
  double apellido_paterno = 0.0;
  std::optional<double> apellido_materno;  // nullopt si falta en alguno de los dos
};
Comparacion comparar(const dominio::RegistroPersona& a, const dominio::RegistroPersona& b);

// /agrupar: grupos y pares con score >= umbral, en el orden del contrato.
dominio::ResultadoAgrupacion agrupar(const std::vector<dominio::RegistroPersona>& registros,
                                     double umbral);

}  // namespace motor::aplicacion
