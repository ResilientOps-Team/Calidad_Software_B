#pragma once

#include <optional>
#include <string>

namespace motor::dominio {

// Registro de persona tal como llega del consumidor (contrato /comparar y
// /agrupar). Los campos se normalizan dentro de comparar.
struct RegistroPersona {
  std::string id;
  std::string nombres;
  std::string apellido_paterno;
  std::optional<std::string> apellido_materno;
  std::optional<std::string> fecha_nacimiento;  // AAAA-MM-DD
};

// Score por campo y total de comparar dos registros. Un campo ausente en
// cualquiera de los dos registros no se compara (nullopt) y no entra en el
// total. Algoritmo jw-ponderado-1: Jaro-Winkler por campo sobre texto
// normalizado, total = media con pesos iguales de los campos comparables.
struct ResultadoComparacion {
  double total = 0.0;
  double nombres = 0.0;
  double apellido_paterno = 0.0;
  std::optional<double> apellido_materno;
};

ResultadoComparacion comparar(const RegistroPersona& a, const RegistroPersona& b);

// Campos de un registro ya normalizados. Normalizar una sola vez por
// registro evita repetir el trabajo en cada par de agrupar (MOT-17).
struct RegistroNormalizado {
  std::string nombres;
  std::string apellido_paterno;
  std::optional<std::string> apellido_materno;
};

RegistroNormalizado normalizar_registro(const RegistroPersona& registro);

// Identico a comparar, sobre campos ya normalizados:
// comparar(a, b) == comparar_normalizados(normalizar_registro(a), normalizar_registro(b)).
ResultadoComparacion comparar_normalizados(const RegistroNormalizado& a,
                                           const RegistroNormalizado& b);

// Redondeo del contrato: los scores se publican con 4 decimales. Lo usan
// agrupar (umbral inclusivo sobre el score publicado) y la capa API de
// /comparar (MOT-08), para que ambos endpoints publiquen el mismo numero.
double redondear_score(double score);

}  // namespace motor::dominio
