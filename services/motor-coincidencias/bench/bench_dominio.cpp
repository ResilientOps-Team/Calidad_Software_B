// MOT-17: microbenchmarks del dominio. Correr en Release; el rango de
// `agrupar` varia el porcentaje de registros sin fecha, el factor que mas
// pesa en el blocking (un registro sin fecha se compara con todos los de su
// inicial).
#include <benchmark/benchmark.h>

#include <random>
#include <string>
#include <vector>

#include "domain/agrupador.hpp"
#include "domain/comparador.hpp"
#include "domain/normalizador.hpp"
#include "domain/similitud.hpp"

namespace {

using motor::dominio::agrupar;
using motor::dominio::comparar;
using motor::dominio::jaro_winkler;
using motor::dominio::levenshtein;
using motor::dominio::normalizar;
using motor::dominio::RegistroPersona;

// Lote sintetico reproducible: el mismo generador documentado en el PR de
// MOT-06 (15 nombres x 20 apellidos, 10 % duplicados con una errata).
std::vector<RegistroPersona> lote_sintetico(int cuantos, int pct_sin_fecha) {
  static const std::vector<std::string> nombres = {
      "José", "María", "Rosa", "Carlos", "Luis", "Ana", "Juan", "Elena",
      "Pedro", "Lucía", "Miguel", "Carmen", "Jorge", "Julia", "Víctor"};
  static const std::vector<std::string> apellidos = {
      "Quispe", "Flores", "Núñez", "Huamán", "Mamani", "Ticona", "Ccahuana",
      "García", "Rodríguez", "Zapata", "Condori", "Chávez", "Vásquez",
      "Torres", "Rojas", "Mendoza", "Castillo", "Ñahui", "Paredes", "Salas"};
  std::mt19937 gen(42);
  std::uniform_int_distribution<int> dn(0, nombres.size() - 1);
  std::uniform_int_distribution<int> da(0, apellidos.size() - 1);
  std::uniform_int_distribution<int> danio(1940, 2005);
  std::uniform_int_distribution<int> d100(0, 99);

  std::vector<RegistroPersona> lote;
  lote.reserve(cuantos);
  for (int i = 0; i < cuantos; ++i) {
    RegistroPersona r;
    // En dos pasos: "R" + to_string dispara un falso -Wrestrict en g++-12,
    // la version minima del proyecto.
    r.id = std::to_string(1000000 + i);
    r.id.insert(0, 1, 'R');
    r.nombres = nombres[dn(gen)];
    r.apellido_paterno = apellidos[da(gen)];
    if (d100(gen) < 90) {
      r.apellido_materno = apellidos[da(gen)];
    }
    if (d100(gen) >= pct_sin_fecha) {
      r.fecha_nacimiento = std::to_string(danio(gen)) + "-06-15";
    }
    if (i > 0 && d100(gen) < 10) {
      r = lote.back();
      r.id = std::to_string(1000000 + i);
      r.id.insert(0, 1, 'R');
      if (!r.apellido_paterno.empty()) {
        r.apellido_paterno.back() = 'Z';
      }
    }
    lote.push_back(std::move(r));
  }
  return lote;
}

void BM_Normalizar(benchmark::State& state) {
  for (auto _ : state) {
    benchmark::DoNotOptimize(normalizar("  José   Dela Cruz Nuñez "));
  }
  state.SetItemsProcessed(state.iterations());
}
BENCHMARK(BM_Normalizar);

void BM_JaroWinkler(benchmark::State& state) {
  for (auto _ : state) {
    benchmark::DoNotOptimize(jaro_winkler("NUÑEZ QUISPE", "NUNEZ QUISPE"));
  }
  state.SetItemsProcessed(state.iterations());
}
BENCHMARK(BM_JaroWinkler);

void BM_Levenshtein(benchmark::State& state) {
  for (auto _ : state) {
    benchmark::DoNotOptimize(levenshtein("NUÑEZ QUISPE", "NUNEZ QUISPE"));
  }
  state.SetItemsProcessed(state.iterations());
}
BENCHMARK(BM_Levenshtein);

void BM_Comparar(benchmark::State& state) {
  const RegistroPersona a{"A", "José", "Núñez", std::string("Quispe"), {}};
  const RegistroPersona b{"B", "JOSE", "NUNEZ", std::string("QUISPE"), {}};
  for (auto _ : state) {
    benchmark::DoNotOptimize(comparar(a, b));
  }
  // items/s = comparaciones/s, el numero del umbral de calidad (>= 50 000).
  state.SetItemsProcessed(state.iterations());
}
BENCHMARK(BM_Comparar);

// El argumento es el porcentaje de registros sin fecha de nacimiento.
void BM_Agrupar10k(benchmark::State& state) {
  const auto lote = lote_sintetico(10000, static_cast<int>(state.range(0)));
  for (auto _ : state) {
    benchmark::DoNotOptimize(agrupar(lote, 0.92));
  }
}
BENCHMARK(BM_Agrupar10k)->Arg(5)->Arg(20)->Arg(50)->Unit(benchmark::kMillisecond);

}  // namespace
