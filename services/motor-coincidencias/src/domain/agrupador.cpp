#include "domain/agrupador.hpp"

#include <algorithm>
#include <cstddef>
#include <map>
#include <numeric>
#include <string>
#include <utility>
#include <vector>


namespace motor::dominio {
namespace {

// Clave de bloque: los primeros 1 o 2 bytes del apellido paterno
// normalizado. Cubre completo el alfabeto espanol tras normalizar (ASCII y
// Ñ de 2 bytes); un lider de 3 o 4 bytes quedaria truncado a 2, lo que solo
// puede juntar registros de mas en un bloque, nunca separar los que deben
// compararse.
std::string inicial_de(const std::string& paterno_normalizado) {
  if (paterno_normalizado.empty()) {
    return {};
  }
  const auto lider = static_cast<unsigned char>(paterno_normalizado[0]);
  const std::size_t largo = lider >= 0xC0 && paterno_normalizado.size() >= 2 ? 2 : 1;
  return paterno_normalizado.substr(0, largo);
}

// Union-find con compresion de caminos para formar las componentes conexas.
class UnionFind {
 public:
  explicit UnionFind(std::size_t n) : padre_(n) {
    std::iota(padre_.begin(), padre_.end(), std::size_t{0});
  }

  std::size_t raiz(std::size_t x) {
    while (padre_[x] != x) {
      padre_[x] = padre_[padre_[x]];
      x = padre_[x];
    }
    return x;
  }

  void unir(std::size_t a, std::size_t b) { padre_[raiz(a)] = raiz(b); }

 private:
  std::vector<std::size_t> padre_;
};

std::string anio_de(const RegistroPersona& registro) {
  return registro.fecha_nacimiento ? registro.fecha_nacimiento->substr(0, 4)
                                   : std::string{};
}

}  // namespace

ResultadoAgrupacion agrupar(const std::vector<RegistroPersona>& registros,
                            double umbral) {
  // Cada registro se normaliza una sola vez (MOT-17): normalizar en cada
  // par repetia el trabajo y duplicaba el tiempo de los lotes grandes.
  std::vector<RegistroNormalizado> normalizados;
  normalizados.reserve(registros.size());
  for (const auto& registro : registros) {
    normalizados.push_back(normalizar_registro(registro));
  }

  // Bloques por inicial; dentro de cada inicial, los con fecha se subdividen
  // por anio y los sin fecha se comparan con todos los de la inicial.
  std::map<std::string, std::vector<std::size_t>> por_inicial;
  for (std::size_t i = 0; i < registros.size(); ++i) {
    por_inicial[inicial_de(normalizados[i].apellido_paterno)].push_back(i);
  }

  ResultadoAgrupacion resultado;
  UnionFind componentes(registros.size());

  auto evaluar = [&](std::size_t i, std::size_t j) {
    // El umbral es inclusivo sobre el score publicado (4 decimales), no
    // sobre el double crudo: 23/25 debe entrar con umbral 0.92.
    const double score =
        redondear_score(comparar_normalizados(normalizados[i], normalizados[j]).total);
    if (score < umbral) {
      return;
    }
    std::string a = registros[i].id;
    std::string b = registros[j].id;
    if (b < a) {
      std::swap(a, b);
    }
    resultado.pares.push_back({std::move(a), std::move(b), score});
    componentes.unir(i, j);
  };

  for (const auto& [inicial, indices] : por_inicial) {
    std::map<std::string, std::vector<std::size_t>> por_anio;
    std::vector<std::size_t> sin_fecha;
    for (const std::size_t i : indices) {
      const std::string anio = anio_de(registros[i]);
      if (anio.empty()) {
        sin_fecha.push_back(i);
      } else {
        por_anio[anio].push_back(i);
      }
    }
    for (const auto& [anio, bloque] : por_anio) {
      for (std::size_t x = 0; x < bloque.size(); ++x) {
        for (std::size_t y = x + 1; y < bloque.size(); ++y) {
          evaluar(bloque[x], bloque[y]);
        }
      }
    }
    for (std::size_t x = 0; x < sin_fecha.size(); ++x) {
      for (const auto& [anio, bloque] : por_anio) {
        for (const std::size_t j : bloque) {
          evaluar(sin_fecha[x], j);
        }
      }
      for (std::size_t y = x + 1; y < sin_fecha.size(); ++y) {
        evaluar(sin_fecha[x], sin_fecha[y]);
      }
    }
  }

  std::sort(resultado.pares.begin(), resultado.pares.end(),
            [](const Par& p, const Par& q) {
              return p.a != q.a ? p.a < q.a : p.b < q.b;
            });

  std::map<std::size_t, std::vector<std::string>> por_raiz;
  for (std::size_t i = 0; i < registros.size(); ++i) {
    por_raiz[componentes.raiz(i)].push_back(registros[i].id);
  }
  for (auto& [raiz, ids] : por_raiz) {
    if (ids.size() < 2) {
      continue;
    }
    std::sort(ids.begin(), ids.end());
    resultado.grupos.push_back(std::move(ids));
  }
  std::sort(resultado.grupos.begin(), resultado.grupos.end(),
            [](const auto& g, const auto& h) { return g.front() < h.front(); });

  return resultado;
}

}  // namespace motor::dominio
