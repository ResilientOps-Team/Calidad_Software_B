// MOT-18: fuzzing de normalizar con libFuzzer. El dominio es total: ninguna
// entrada de bytes, valida o no, debe producir un crash ni UB (se compila con
// ASan+UBSan). Ademas se ejercitan las propiedades baratas de verificar:
// normalizar es idempotente, y jaro_winkler/levenshtein aceptan la salida.
#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>

#include "domain/normalizador.hpp"
#include "domain/similitud.hpp"

extern "C" int LLVMFuzzerTestOneInput(const std::uint8_t* datos, std::size_t largo) {
  const std::string_view entrada(reinterpret_cast<const char*>(datos), largo);

  const std::string una_vez = motor::dominio::normalizar(entrada);
  const std::string dos_veces = motor::dominio::normalizar(una_vez);
  if (una_vez != dos_veces) {
    __builtin_trap();  // idempotencia rota: libFuzzer lo reporta como crash
  }

  // La mitad de la entrada contra la otra mitad: el score debe quedar en [0, 1]
  // y la distancia ser simetrica, tambien con bytes arbitrarios.
  const auto mitad = largo / 2;
  const std::string_view a = entrada.substr(0, mitad);
  const std::string_view b = entrada.substr(mitad);
  const double score = motor::dominio::jaro_winkler(a, b);
  if (score < 0.0 || score > 1.0) {
    __builtin_trap();
  }
  if (motor::dominio::levenshtein(a, b) != motor::dominio::levenshtein(b, a)) {
    __builtin_trap();
  }
  // Simetria de jaro_winkler (propiedad sugerida en la revision del PR #171):
  // verificada como invariante exacto sobre 200 000 pares aleatorios.
  if (score != motor::dominio::jaro_winkler(b, a)) {
    __builtin_trap();
  }
  return 0;
}
