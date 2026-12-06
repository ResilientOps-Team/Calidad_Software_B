#include "api/validacion.hpp"

#include <algorithm>
#include <cstddef>
#include <functional>
#include <initializer_list>
#include <string>
#include <string_view>
#include <utility>

#include "api/puntero.hpp"
#include "application/nombres.hpp"

namespace motor::api {

namespace {

using ated::chasis::ErrorDeCampo;
using nlohmann::json;

constexpr std::size_t kMaxElementos = 10000;  // maxItems de valores y registros
constexpr std::size_t kMaxNombre = 100;       // maxLength de Nombre

// --- Texto -------------------------------------------------------------------
// Los strings ya son UTF-8 valido: nlohmann rechaza el resto (lectura.cpp).

std::size_t code_points(std::string_view texto) {
  return static_cast<std::size_t>(std::count_if(texto.begin(), texto.end(), [](char c) {
    return (static_cast<unsigned char>(c) & 0xC0) != 0x80;  // no es byte de continuacion
  }));
}

// \s de ECMA-262 (§12.2 WhiteSpace y §12.3 LineTerminator), con los Zs de
// Unicode 18.0.0.
bool es_espacio_ecma(char32_t c) {
  return c == 0x09 || c == 0x0A || c == 0x0B || c == 0x0C || c == 0x0D || c == 0x20 ||
         c == 0xA0 || c == 0x1680 || (c >= 0x2000 && c <= 0x200A) || c == 0x2028 ||
         c == 0x2029 || c == 0x202F || c == 0x205F || c == 0x3000 || c == 0xFEFF;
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

  // Nombre: minLength 1, maxLength 100, no vacio al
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

// Stubs: las pruebas deben fallar por asercion.
std::vector<ErrorDeCampo> validar_comparar(const json&) { return {}; }
std::vector<ErrorDeCampo> validar_agrupar(const json&) { return {}; }

}  // namespace motor::api
