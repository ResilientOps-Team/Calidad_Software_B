#include "api/puntero.hpp"

namespace motor::api {

namespace {

// fragment = *( pchar / "/" / "?" ), pchar = unreserved / pct-encoded /
// sub-delims / ":" / "@" (RFC 3986 §3.5 y §3.3).
bool cabe_en_fragmento(unsigned char c) {
  if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9')) {
    return true;
  }
  return std::string_view("-._~!$&'()*+,;=:@/?").find(static_cast<char>(c)) !=
         std::string_view::npos;
}

void agregar_codificado(std::string& salida, char c) {
  constexpr char kHex[] = "0123456789ABCDEF";
  const auto byte = static_cast<unsigned char>(c);
  if (cabe_en_fragmento(byte)) {
    salida += c;
    return;
  }
  salida += '%';
  salida += kHex[byte >> 4];
  salida += kHex[byte & 0x0F];
}

}  // namespace

std::string puntero_fragmento(const std::vector<std::string>& segmentos) {
  std::string salida = "#";
  for (const auto& segmento : segmentos) {
    salida += '/';
    for (const char c : segmento) {
      if (c == '~') {
        salida += "~0";
      } else if (c == '/') {
        salida += "~1";
      } else {
        agregar_codificado(salida, c);
      }
    }
  }
  return salida;
}

}  // namespace motor::api
