// Servidor HTTP del motor: las rutas del contrato (api/openapi.yaml) con el
// chasis instalado (/health, /ready, /metrics, traceparent, logs JSON y
// errores RFC 9457).
//
//   ./build/motor > logs.jsonl     (puerto 8082; ATED_PORT lo cambia)
//   ./build/motor --salud          (HEALTHCHECK de la imagen: 0 si /health da 200)

#include <pthread.h>
#include <signal.h>
#include <unistd.h>

#include <atomic>
#include <iostream>
#include <memory>
#include <string>
#include <string_view>
#include <thread>

#include "api/config_motor.hpp"
#include "api/rutas.hpp"
#include "ated/chasis/adaptador_httplib.hpp"

int main(int argc, char* argv[]) {
  using namespace ated::chasis;

  // SIGINT y SIGTERM se bloquean antes de crear hilos y los atiende un hilo con
  // sigwait: Server::stop() no se puede llamar desde un manejador de senales.
  sigset_t senales;
  sigemptyset(&senales);
  sigaddset(&senales, SIGINT);
  sigaddset(&senales, SIGTERM);
  pthread_sigmask(SIG_BLOCK, &senales, nullptr);

  Config config;
  try {
    config = motor::api::leer_config_motor();
  } catch (const ErrorDeConfig& error) {
    std::cerr << error.what() << '\n';  // todavia no hay identidad para el log
    return 1;
  }
  // HEALTHCHECK de la imagen (MOT-11), que no tiene shell ni curl: el mismo
  // binario pregunta a /health del motor que corre en el contenedor.
  if (argc > 1) {
    if (argc == 2 && std::string_view(argv[1]) == "--salud") {
      return comprobar_salud(config.puerto) ? 0 : 1;
    }
    std::cerr << "uso: motor [--salud]\n";
    return 2;
  }

  Logger logger(config.identidad, std::cout);
  Metricas metricas(config.identidad.servicio);
  Disponibilidad disponibilidad;
  httplib::Server servidor;
  // SLI de MOT-19: el mismo histograma observa en /agrupar y sale en /metrics.
  const auto lote = std::make_shared<motor::api::HistogramaLote>(config.identidad.servicio);
  instalar(servidor, {config.identidad, logger, metricas, disponibilidad,
                      [lote] { return lote->exponer(); }});
  motor::api::registrar_rutas(
      servidor, std::make_shared<motor::api::Admision>(motor::api::limite_agrupar_por_defecto()),
      lote);

  const auto puerto = std::to_string(config.puerto);
  if (!servidor.bind_to_port("0.0.0.0", config.puerto)) {
    logger.escribir(Nivel::Error, "no se pudo escuchar en el puerto " + puerto);
    return 1;
  }

  // Al apagarse, /ready vuelve a 503 (contrato) y stop() deja terminar las
  // peticiones en curso.
  std::atomic<bool> senal_recibida{false};
  std::thread apagado([&] {
    int senal = 0;
    sigwait(&senales, &senal);
    senal_recibida = true;
    disponibilidad.marcar_no_lista();
    logger.escribir(Nivel::Info, "señal recibida: apagando");
    servidor.stop();
  });

  disponibilidad.marcar_lista();
  logger.escribir(Nivel::Info, "escuchando en el puerto " + puerto);
  const bool sin_error = servidor.listen_after_bind();
  if (!senal_recibida) {
    kill(getpid(), SIGTERM);  // listen termino solo: despierta al hilo de apagado
  }
  apagado.join();
  logger.escribir(Nivel::Info, "servidor detenido");
  return sin_error ? 0 : 1;
}
