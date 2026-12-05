#include "ated/chasis/adaptador_httplib.hpp"

namespace ated::chasis {

// Stub para que los tests compilen y fallen por asercion.
void instalar(httplib::Server&, PiezasChasis, OpcionesHttp) {}

std::string_view trace_id_de(const httplib::Response&) { return ""; }

void responder_problema(httplib::Response&, const Problema&) {}

}  // namespace ated::chasis
