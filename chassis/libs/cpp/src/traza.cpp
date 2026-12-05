#include "ated/chasis/traza.hpp"

namespace ated::chasis {

std::optional<Traza> parsear_traceparent(std::string_view /*cabecera*/) {
  return std::nullopt;  // stub: los tests de parseo fallan por asercion
}

}  // namespace ated::chasis
