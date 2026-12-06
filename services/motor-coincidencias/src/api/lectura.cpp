#include "api/lectura.hpp"

#include <algorithm>
#include <cctype>
#include <unordered_set>
#include <utility>

#include "api/puntero.hpp"

namespace motor::api {

namespace {

using ated::chasis::ErrorDeCampo;
using nlohmann::json;

constexpr std::string_view kSinValidar = "El cuerpo no es JSON válido";

// RFC 9110 §8.3.1: tipo y subtipo no distinguen mayusculas; los parametros se
// ignoran porque application/json no define ninguno (RFC 8259 §11).
bool es_application_json(std::string_view valor) {
  constexpr std::string_view kTipo = "application/json";
  valor = valor.substr(0, valor.find(';'));
  const auto inicio = valor.find_first_not_of(" \t");
  if (inicio == std::string_view::npos) {
    return false;
  }
  valor = valor.substr(inicio, valor.find_last_not_of(" \t") - inicio + 1);
  return std::equal(valor.begin(), valor.end(), kTipo.begin(), kTipo.end(), [](char a, char b) {
    return std::tolower(static_cast<unsigned char>(a)) == b;
  });
}

enum class Falla { ninguna, profundidad, valores, sintaxis, utf8, rango };

// Primera pasada (SAX, lineal y sin construir el DOM): corta en cuanto el
// cuerpo supera un tope, anota las claves repetidas y clasifica los errores.
// Lleva el camino actual para dar el puntero de cada error.
class Inspector final : public json::json_sax_t {
 public:
  Falla falla = Falla::ninguna;
  std::size_t byte = 0;               // posicion del error de nlohmann
  std::string puntero;                // del numero fuera de rango
  std::vector<ErrorDeCampo> repetidas;

  bool null() override { return escalar(); }
  bool boolean(bool) override { return escalar(); }
  bool number_integer(number_integer_t) override { return escalar(); }
  bool number_unsigned(number_unsigned_t) override { return escalar(); }
  bool number_float(number_float_t, const string_t&) override { return escalar(); }
  bool string(string_t&) override { return escalar(); }
  bool binary(binary_t&) override { return escalar(); }
  bool start_object(std::size_t) override { return abrir(true); }
  bool end_object() override { return cerrar(); }
  bool start_array(std::size_t) override { return abrir(false); }
  bool end_array() override { return cerrar(); }

  bool key(string_t& clave) override {
    auto& marco = marcos_.back();
    marco.clave = clave;
    if (!marco.claves.insert(clave).second) {
      repetidas.push_back({puntero_fragmento(camino()), "clave repetida en el objeto"});
    }
    return true;
  }

  bool parse_error(std::size_t posicion, const std::string&,
                   const nlohmann::detail::exception& error) override {
    byte = posicion;
    if (dynamic_cast<const json::out_of_range*>(&error) != nullptr) {
      falla = Falla::rango;  // p. ej. 1e400: JSON valido, pero no cabe en double
      puntero = puntero_fragmento(camino());
    } else if (std::string_view(error.what()).find("ill-formed UTF-8 byte") !=
               std::string_view::npos) {
      falla = Falla::utf8;
    } else {
      falla = Falla::sintaxis;
    }
    return false;
  }

 private:
  struct Marco {
    bool es_objeto = false;
    std::size_t indice = 0;  // arreglo: elemento en curso
    std::string clave;       // objeto: clave en curso
    std::unordered_set<std::string> claves;
  };
  std::vector<Marco> marcos_;
  std::size_t valores_ = 0;

  std::vector<std::string> camino() const {
    std::vector<std::string> segmentos;
    segmentos.reserve(marcos_.size());
    for (const auto& marco : marcos_) {
      segmentos.push_back(marco.es_objeto ? marco.clave : std::to_string(marco.indice));
    }
    return segmentos;
  }

  bool contar() {
    if (++valores_ > kMaxValores) {
      falla = Falla::valores;
      return false;
    }
    return true;
  }

  // Un valor terminado hace avanzar el indice del arreglo que lo contiene.
  void avanzar() {
    if (!marcos_.empty() && !marcos_.back().es_objeto) {
      ++marcos_.back().indice;
    }
  }

  bool escalar() {
    if (!contar()) {
      return false;
    }
    avanzar();
    return true;
  }

  bool abrir(bool es_objeto) {
    if (marcos_.size() >= kMaxProfundidad) {
      falla = Falla::profundidad;
      return false;
    }
    if (!contar()) {
      return false;
    }
    marcos_.push_back(Marco{es_objeto, 0, {}, {}});
    return true;
  }

  bool cerrar() {
    marcos_.pop_back();
    avanzar();
    return true;
  }
};

Rechazo json_invalido(std::string detalle) { return Rechazo{400, std::move(detalle), {}}; }

Rechazo sintaxis(std::size_t byte) {
  return json_invalido(std::string(kSinValidar) + ": error de sintaxis cerca del byte " +
                       std::to_string(byte) + ".");
}

Rechazo en_la_raiz(std::string detalle) {
  return rechazo_de_validacion({ErrorDeCampo{"#", std::move(detalle)}});
}

}  // namespace

Lectura leer_cuerpo(std::string_view content_type, std::string_view cuerpo) {
  if (!es_application_json(content_type)) {
    return Rechazo{415, "El Content-Type debe ser application/json.", {}};
  }

  Inspector inspector;
  const bool completo = json::sax_parse(cuerpo.begin(), cuerpo.end(), &inspector);
  switch (inspector.falla) {
    case Falla::profundidad:
      return en_la_raiz("el JSON anida más de " + std::to_string(kMaxProfundidad) + " niveles");
    case Falla::valores:
      return en_la_raiz("el JSON tiene más de " + std::to_string(kMaxValores) + " valores");
    case Falla::utf8:
      return json_invalido(std::string(kSinValidar) + ": UTF-8 mal formado.");
    case Falla::sintaxis:
      return sintaxis(inspector.byte);
    case Falla::rango:
      return rechazo_de_validacion(
          {ErrorDeCampo{inspector.puntero, "número fuera del rango representable"}});
    case Falla::ninguna:
      break;
  }
  if (!inspector.repetidas.empty()) {
    return rechazo_de_validacion(std::move(inspector.repetidas));
  }

  // Segunda pasada: el DOM, ya acotado por los topes. No deberia fallar.
  auto documento = json::parse(cuerpo.begin(), cuerpo.end(), nullptr, false);
  if (!completo || documento.is_discarded()) {
    return sintaxis(inspector.byte);
  }
  return documento;
}

Rechazo rechazo_de_validacion(std::vector<ErrorDeCampo> errores) {
  const auto total = errores.size();
  if (errores.size() > ated::chasis::kMaxErrores) {
    errores.erase(errores.begin() + static_cast<std::ptrdiff_t>(ated::chasis::kMaxErrores),
                  errores.end());
  }
  return Rechazo{422,
                 std::to_string(total) + (total == 1 ? " error" : " errores") + " en la petición",
                 std::move(errores)};
}

}  // namespace motor::api
