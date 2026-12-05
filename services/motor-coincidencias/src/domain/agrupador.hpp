#pragma once

#include <string>
#include <vector>

#include "domain/comparador.hpp"

namespace motor::dominio {

// Par de registros con score >= umbral. Siempre a < b (orden por bytes).
struct Par {
  std::string a;
  std::string b;
  double score = 0.0;
};

// Resultado de agrupar un lote (contrato /agrupar):
// - pares: score >= umbral, ordenados por (a, b).
// - grupos: componentes conexas de los pares, con 2 o mas ids; ids
//   ascendentes dentro del grupo y grupos ordenados por su primer id.
struct ResultadoAgrupacion {
  std::vector<std::vector<std::string>> grupos;
  std::vector<Par> pares;
};

// Compara solo dentro de bloques (inicial del apellido paterno normalizado +
// anio de nacimiento); un registro sin fecha se compara con todos los de su
// inicial. Los ids del lote deben ser unicos (lo valida la capa API).
ResultadoAgrupacion agrupar(const std::vector<RegistroPersona>& registros,
                            double umbral);

}  // namespace motor::dominio
