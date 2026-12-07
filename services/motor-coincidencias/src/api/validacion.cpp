#include "api/validacion.hpp"

#include <algorithm>
#include <cstddef>
#include <functional>
#include <initializer_list>
#include <iterator>
#include <optional>
#include <string>
#include <string_view>
#include <unordered_set>
#include <utility>

#include "api/puntero.hpp"
#include "application/nombres.hpp"

namespace motor::api {

namespace {

using ated::chasis::ErrorDeCampo;
using nlohmann::json;

constexpr std::size_t kMaxElementos = 10000;  // maxItems de valores y registros
constexpr std::size_t kMaxNombre = 100;       // maxLength de Nombre
constexpr double kUmbralMinimo = 0.85;

// --- Texto -------------------------------------------------------------------
// Los strings ya son UTF-8 valido: nlohmann rechaza el resto (lectura.cpp).

std::size_t code_points(std::string_view texto) {
  return static_cast<std::size_t>(std::count_if(texto.begin(), texto.end(), [](char c) {
    return (static_cast<unsigned char>(c) & 0xC0) != 0x80;  // no es byte de continuacion
  }));
}

// \s de ECMA-262 (§12.2 WhiteSpace y §12.3 LineTerminator), con los Zs de
// Unicode 18.0.0: la tabla de puntos sueltos mas el rango U+2000..200A.
constexpr char32_t kEspaciosEcma[] = {0x09,   0x0A,   0x0B,   0x0C,   0x0D,   0x20,   0xA0,
                                      0x1680, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF};

bool es_espacio_ecma(char32_t c) {
  if (c >= 0x2000 && c <= 0x200A) {
    return true;
  }
  return std::find(std::begin(kEspaciosEcma), std::end(kEspaciosEcma), c) !=
         std::end(kEspaciosEcma);
}

// `pattern: '\S'`: algun code point que no sea espacio.
bool tiene_no_espacio(std::string_view texto) {
  for (std::size_t i = 0; i < texto.size();) {
    const auto c = static_cast<unsigned char>(texto[i]);
    const std::size_t largo = c < 0x80 ? 1 : c < 0xE0 ? 2 : c < 0xF0 ? 3 : 4;
    char32_t punto = largo == 1 ? c : largo == 2 ? c & 0x1F : largo == 3 ? c & 0x0F : c & 0x07;
    for (std::size_t k = 1; k < largo && i + k < texto.size(); ++k) {
      punto = (punto << 6) | (static_cast<unsigned char>(texto[i + k]) & 0x3F);
    }
    if (!es_espacio_ecma(punto)) {
      return true;
    }
    i += largo;
  }
  return false;
}

bool es_id(std::string_view id) {
  return !id.empty() && id.size() <= 64 && std::all_of(id.begin(), id.end(), [](char c) {
    return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
           c == '.' || c == '_' || c == '-';
  });
}

// --- Fechas: full-date de RFC 3339 §5.6 -------------------------------------

enum class Fecha { valida, mal_formada, inexistente };

// El numero de `cuantos` digitos desde `desde`, o -1 si algo no es un digito.
int digitos(std::string_view texto, std::size_t desde, std::size_t cuantos) {
  int valor = 0;
  for (std::size_t i = desde; i < desde + cuantos; ++i) {
    if (texto[i] < '0' || texto[i] > '9') {
      return -1;
    }
    valor = valor * 10 + (texto[i] - '0');
  }
  return valor;
}

struct AnioMesDia {
  int anio, mes, dia;
};

// AAAA-MM-DD con solo digitos, o nullopt si esta mal formada.
std::optional<AnioMesDia> leer_anio_mes_dia(std::string_view texto) {
  if (texto.size() != 10 || texto[4] != '-' || texto[7] != '-') {
    return std::nullopt;
  }
  const AnioMesDia fecha{digitos(texto, 0, 4), digitos(texto, 5, 2), digitos(texto, 8, 2)};
  if (fecha.anio < 0 || fecha.mes < 0 || fecha.dia < 0) {
    return std::nullopt;
  }
  return fecha;
}

int dias_del_mes(int anio, int mes) {
  const bool bisiesto = (anio % 4 == 0 && anio % 100 != 0) || anio % 400 == 0;  // RFC 3339, Ap. C
  constexpr int kDias[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
  return mes == 2 && bisiesto ? 29 : kDias[mes - 1];
}

Fecha revisar_fecha(std::string_view texto) {
  const auto fecha = leer_anio_mes_dia(texto);
  if (!fecha) {
    return Fecha::mal_formada;
  }
  if (fecha->mes < 1 || fecha->mes > 12 || fecha->dia < 1) {
    return Fecha::inexistente;
  }
  return fecha->dia <= dias_del_mes(fecha->anio, fecha->mes) ? Fecha::valida
                                                             : Fecha::inexistente;
}

// --- Recorrido -----------------------------------------------------------------

class Validador {
 public:
  using Regla = std::function<void(const json&)>;

  struct Campo {
    std::string_view nombre;
    bool obligatorio;
    Regla regla;
  };

  std::vector<ErrorDeCampo> errores;

  // Los campos se revisan en el orden dado; despues, los que sobran
  // (additionalProperties: false).
  void objeto(const json& valor, std::initializer_list<Campo> campos) {
    if (!valor.is_object()) {
      return error("debe ser un objeto");
    }
    for (const auto& campo : campos) {
      const auto it = valor.find(campo.nombre);
      if (it != valor.end()) {
        en(std::string(campo.nombre), [&] { campo.regla(*it); });
      } else if (campo.obligatorio) {
        en(std::string(campo.nombre), [&] { error("campo obligatorio"); });
      }
    }
    // Con iterador y no con structured bindings: Clang < 16 no deja
    // capturarlas en una lambda.
    for (auto it = valor.begin(); it != valor.end(); ++it) {
      const auto& clave = it.key();
      const bool conocido = std::any_of(campos.begin(), campos.end(),
                                        [&](const Campo& c) { return c.nombre == clave; });
      if (!conocido) {
        en(clave, [&] { error("campo no permitido"); });
      }
    }
  }

  // Un arreglo de como mucho 10 000 elementos (`unidad`: "valores", "registros").
  void arreglo(const json& valor, std::size_t minimo, std::string_view unidad, const Regla& regla) {
    if (!valor.is_array()) {
      return error("debe ser un arreglo");
    }
    if (valor.size() < minimo) {
      error("debe tener al menos " + std::to_string(minimo) + " valor");
    } else if (valor.size() > kMaxElementos) {
      error("supera los " + std::to_string(kMaxElementos) + " " + std::string(unidad));
    }
    for (std::size_t i = 0; i < valor.size(); ++i) {
      en(std::to_string(i), [&] { regla(valor[i]); });
    }
  }

  void nombre(const json& valor) {
    if (!valor.is_string()) {
      return error("debe ser un texto");
    }
    texto_de_nombre(valor.get_ref<const std::string&>());
  }

  void apellido_materno(const json& valor) {
    if (valor.is_null()) {
      return;
    }
    if (!valor.is_string()) {
      return error("debe ser un texto o null");
    }
    texto_de_nombre(valor.get_ref<const std::string&>());
  }

  void fecha(const json& valor) {
    if (valor.is_null()) {
      return;
    }
    if (!valor.is_string()) {
      return error("debe ser un texto o null");
    }
    switch (revisar_fecha(valor.get_ref<const std::string&>())) {
      case Fecha::mal_formada: return error("debe ser una fecha AAAA-MM-DD");
      case Fecha::inexistente: return error("la fecha no existe en el calendario");
      case Fecha::valida: return;
    }
  }

  // `ids`: los ya vistos en el lote; nullptr si no hace falta que sean unicos.
  void id(const json& valor, std::unordered_set<std::string>* ids) {
    if (!valor.is_string()) {
      return error("debe ser un texto");
    }
    const auto& texto = valor.get_ref<const std::string&>();
    if (!es_id(texto)) {
      return error("debe tener de 1 a 64 caracteres entre A-Z, a-z, 0-9, punto, guion y guion bajo");
    }
    if (ids != nullptr && !ids->insert(texto).second) {
      error("id repetido en el lote: " + texto);
    }
  }

  void registro(const json& valor, std::unordered_set<std::string>* ids) {
    objeto(valor, {{"id", true, [&](const json& v) { id(v, ids); }},
                   {"nombres", true, [&](const json& v) { nombre(v); }},
                   {"apellido_paterno", true, [&](const json& v) { nombre(v); }},
                   {"apellido_materno", false, [&](const json& v) { apellido_materno(v); }},
                   {"fecha_nacimiento", false, [&](const json& v) { fecha(v); }}});
  }

  void umbral(const json& valor) {
    if (!valor.is_number()) {
      return error("debe ser un número");
    }
    const auto numero = valor.get<double>();
    if (numero < kUmbralMinimo || numero > 1.0) {
      error("debe estar entre 0.85 y 1");
    }
  }

 private:
  std::vector<std::string> camino_;

  void error(std::string detalle) {
    errores.push_back({puntero_fragmento(camino_), std::move(detalle)});
  }

  template <typename Accion>
  void en(std::string segmento, Accion accion) {
    camino_.push_back(std::move(segmento));
    accion();
    camino_.pop_back();
  }

  // Nombre y apellido_materno: minLength 1, maxLength 100, no vacio al
  // normalizar (MOT-03, D8) y pattern \S. Solo el primer error.
  void texto_de_nombre(const std::string& texto) {
    const auto largo = code_points(texto);
    if (largo == 0) {
      error("no puede estar vacío");
    } else if (largo > kMaxNombre) {
      error("supera los " + std::to_string(kMaxNombre) + " caracteres");
    } else if (aplicacion::queda_vacio_al_normalizar(texto)) {
      error("queda vacío al normalizarlo");
    } else if (!tiene_no_espacio(texto)) {
      error("solo tiene espacios");
    }
  }
};

}  // namespace

std::vector<ErrorDeCampo> validar_normalizar(const json& cuerpo) {
  Validador v;
  v.objeto(cuerpo, {{"valores", true, [&](const json& valores) {
                       v.arreglo(valores, 1, "valores", [&](const json& x) { v.nombre(x); });
                     }}});
  return std::move(v.errores);
}

std::vector<ErrorDeCampo> validar_comparar(const json& cuerpo) {
  Validador v;
  const auto registro = [&](const json& r) { v.registro(r, nullptr); };
  v.objeto(cuerpo, {{"a", true, registro}, {"b", true, registro}});
  return std::move(v.errores);
}

std::vector<ErrorDeCampo> validar_agrupar(const json& cuerpo) {
  Validador v;
  std::unordered_set<std::string> ids;
  v.objeto(cuerpo, {{"umbral", true, [&](const json& u) { v.umbral(u); }},
                    {"registros", true, [&](const json& registros) {
                       v.arreglo(registros, 0, "registros",
                                 [&](const json& r) { v.registro(r, &ids); });
                     }}});
  return std::move(v.errores);
}

}  // namespace motor::api
