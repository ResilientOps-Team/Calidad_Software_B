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

// Cada registro se normaliza una sola vez (MOT-17): normalizar en cada par
// repetia el trabajo y duplicaba el tiempo de los lotes grandes.
std::vector<RegistroNormalizado> normalizar_lote(const std::vector<RegistroPersona>& registros) {
  std::vector<RegistroNormalizado> normalizados;
  normalizados.reserve(registros.size());
  for (const auto& registro : registros) {
    normalizados.push_back(normalizar_registro(registro));
  }
  return normalizados;
}

// Los indices de una inicial separados por anio de nacimiento; sin fecha, aparte.
struct IndicesDeInicial {
  std::map<std::string, std::vector<std::size_t>> por_anio;
  std::vector<std::size_t> sin_fecha;
};

IndicesDeInicial separar_por_anio(const std::vector<std::size_t>& indices,
                                  const std::vector<RegistroPersona>& registros) {
  IndicesDeInicial separados;
  for (const std::size_t i : indices) {
    const std::string anio = anio_de(registros[i]);
    if (anio.empty()) {
      separados.sin_fecha.push_back(i);
    } else {
      separados.por_anio[anio].push_back(i);
    }
  }
  return separados;
}

// Pares candidatos de una inicial: los con fecha solo contra su mismo anio...
template <typename Evaluar>
void evaluar_por_anio(const IndicesDeInicial& separados, Evaluar&& evaluar) {
  for (const auto& [anio, bloque] : separados.por_anio) {
    for (std::size_t x = 0; x < bloque.size(); ++x) {
      for (std::size_t y = x + 1; y < bloque.size(); ++y) {
        evaluar(bloque[x], bloque[y]);
      }
    }
  }
}

// ... y los sin fecha contra todos los de la inicial, incluidos ellos mismos.
template <typename Evaluar>
void evaluar_sin_fecha(const IndicesDeInicial& separados, Evaluar&& evaluar) {
  for (std::size_t x = 0; x < separados.sin_fecha.size(); ++x) {
    for (const auto& [anio, bloque] : separados.por_anio) {
      for (const std::size_t j : bloque) {
        evaluar(separados.sin_fecha[x], j);
      }
    }
    for (std::size_t y = x + 1; y < separados.sin_fecha.size(); ++y) {
      evaluar(separados.sin_fecha[x], separados.sin_fecha[y]);
    }
  }
}

// Los grupos con 2 o mas ids, cada uno ordenado, y entre si por el primer id.
std::vector<std::vector<std::string>> grupos_ordenados(
    UnionFind& componentes, const std::vector<RegistroPersona>& registros) {
  std::map<std::size_t, std::vector<std::string>> por_raiz;
  for (std::size_t i = 0; i < registros.size(); ++i) {
    por_raiz[componentes.raiz(i)].push_back(registros[i].id);
  }
  std::vector<std::vector<std::string>> grupos;
  for (auto& [raiz, ids] : por_raiz) {
    if (ids.size() < 2) {
      continue;
    }
    std::sort(ids.begin(), ids.end());
    grupos.push_back(std::move(ids));
  }
  std::sort(grupos.begin(), grupos.end(),
            [](const auto& g, const auto& h) { return g.front() < h.front(); });
  return grupos;
}

}  // namespace

ResultadoAgrupacion agrupar(const std::vector<RegistroPersona>& registros,
                            double umbral) {
  const auto normalizados = normalizar_lote(registros);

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
    const auto separados = separar_por_anio(indices, registros);
    evaluar_por_anio(separados, evaluar);
    evaluar_sin_fecha(separados, evaluar);
  }

  std::sort(resultado.pares.begin(), resultado.pares.end(),
            [](const Par& p, const Par& q) {
              return p.a != q.a ? p.a < q.a : p.b < q.b;
            });
  resultado.grupos = grupos_ordenados(componentes, registros);
  return resultado;
}

}  // namespace motor::dominio
