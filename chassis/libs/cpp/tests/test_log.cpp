#include "ated/chasis/log.hpp"

#include <gtest/gtest.h>
#include <nlohmann/json.hpp>

#include <chrono>
#include <cstdint>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

namespace {

using ated::chasis::Identidad;
using ated::chasis::linea_log;
using ated::chasis::Logger;
using ated::chasis::Nivel;
using ated::chasis::nombre_nivel;
using ated::chasis::timestamp_utc;
using json = nlohmann::json;
using namespace std::chrono_literals;

// 2026-12-04T21:15:30Z = 1796418930 s desde 1970 (calculado con Python, datetime UTC).
const std::chrono::system_clock::time_point kInstante{std::chrono::seconds{1796418930}};
constexpr const char* kTraza = "4bf92f3577b34da6a3ce929d0e0e4736";
const Identidad kIdentidad{"motor-coincidencias", "0.1.0", "centro"};

json leer(const std::string& texto) {
  auto documento = json::parse(texto, nullptr, /*allow_exceptions=*/false);
  EXPECT_FALSE(documento.is_discarded()) << "no es JSON: " << texto;
  return documento;
}

std::vector<std::string> lineas(const std::string& texto) {
  std::vector<std::string> resultado;
  std::istringstream entrada(texto);
  for (std::string linea; std::getline(entrada, linea);) {
    resultado.push_back(linea);
  }
  return resultado;
}

TEST(TimestampUtc, Iso8601ConMilisegundosYZ) {
  EXPECT_EQ(timestamp_utc(kInstante + 123ms), "2026-12-04T21:15:30.123Z");
}

TEST(TimestampUtc, RellenaLosMilisegundosConCeros) {
  EXPECT_EQ(timestamp_utc(kInstante + 7ms), "2026-12-04T21:15:30.007Z");
  EXPECT_EQ(timestamp_utc(kInstante), "2026-12-04T21:15:30.000Z");
}

TEST(TimestampUtc, TruncaLoQueNoLlegaAUnMilisegundo) {
  EXPECT_EQ(timestamp_utc(kInstante + 123999us), "2026-12-04T21:15:30.123Z");
}

TEST(TimestampUtc, DiaBisiesto) {
  // 2000-02-29T23:59:59Z = 951868799 s.
  const std::chrono::system_clock::time_point bisiesto{std::chrono::seconds{951868799}};
  EXPECT_EQ(timestamp_utc(bisiesto + 999ms), "2000-02-29T23:59:59.999Z");
}

TEST(Nivel, NombresDelEstandar) {
  EXPECT_EQ(nombre_nivel(Nivel::Debug), "DEBUG");
  EXPECT_EQ(nombre_nivel(Nivel::Info), "INFO");
  EXPECT_EQ(nombre_nivel(Nivel::Warn), "WARN");
  EXPECT_EQ(nombre_nivel(Nivel::Error), "ERROR");
}

TEST(LineaLog, TieneLosSieteCamposDelEstandar) {
  const auto documento =
      leer(linea_log(kInstante + 123ms, Nivel::Info, kIdentidad, kTraza, "lote agrupado"));
  EXPECT_EQ(documento.size(), 7U);
  EXPECT_EQ(documento.value("timestamp", ""), "2026-12-04T21:15:30.123Z");
  EXPECT_EQ(documento.value("level", ""), "INFO");
  EXPECT_EQ(documento.value("service", ""), "motor-coincidencias");
  EXPECT_EQ(documento.value("version", ""), "0.1.0");
  EXPECT_EQ(documento.value("node", ""), "centro");
  EXPECT_EQ(documento.value("trace_id", ""), kTraza);
  EXPECT_EQ(documento.value("message", ""), "lote agrupado");
}

TEST(LineaLog, EmpiezaPorElTimestamp) {
  const auto texto = linea_log(kInstante, Nivel::Info, kIdentidad, kTraza, "x");
  EXPECT_EQ(texto.rfind("{\"timestamp\":", 0), 0U) << texto;
}

TEST(LineaLog, UnSaltoEnElMensajeNoParteLaLinea) {
  const auto texto = linea_log(kInstante, Nivel::Warn, kIdentidad, kTraza, "uno\ndos");
  EXPECT_EQ(texto.find('\n'), std::string::npos) << texto;
  EXPECT_EQ(leer(texto).value("message", ""), "uno\ndos");
}

TEST(LineaLog, Utf8InvalidoNoLanza) {
  std::string texto;
  ASSERT_NO_THROW(texto = linea_log(kInstante, Nivel::Error, kIdentidad, kTraza, "mal \xC3("));
  EXPECT_EQ(leer(texto).value("message", ""), "mal \xEF\xBF\xBD(");
}

Logger logger_fijo(std::ostream& salida) {
  return Logger(kIdentidad, salida, [] { return kInstante; }, [] { return std::uint64_t{0xab}; });
}

TEST(Logger, EscribeUnaLineaTerminadaEnSalto) {
  std::ostringstream salida;
  auto logger = logger_fijo(salida);
  logger.escribir(Nivel::Info, kTraza, "lote agrupado");
  EXPECT_EQ(salida.str(), linea_log(kInstante, Nivel::Info, kIdentidad, kTraza, "lote agrupado") + "\n");
}

TEST(Logger, SinPeticionUsaUnTraceIdNuevo) {
  std::ostringstream salida;
  auto logger = logger_fijo(salida);
  logger.escribir(Nivel::Info, "servidor escuchando en el puerto 8082");
  EXPECT_EQ(leer(lineas(salida.str()).at(0)).value("trace_id", ""),
            "00000000000000ab00000000000000ab");
}

// Riesgo M5: varios hilos no deben mezclar sus lineas. Ejecutar tambien con
// -DCHASIS_TSAN=ON.
TEST(Logger, VariosHilosNoMezclanLineas) {
  constexpr int kHilos = 8;
  constexpr int kPorHilo = 200;
  std::ostringstream salida;
  Logger logger(kIdentidad, salida);
  std::vector<std::thread> hilos;
  for (int h = 0; h < kHilos; ++h) {
    hilos.emplace_back([&logger, h] {
      for (int i = 0; i < kPorHilo; ++i) {
        logger.escribir(Nivel::Info, kTraza, "hilo " + std::to_string(h) + " evento " + std::to_string(i));
      }
    });
  }
  for (auto& hilo : hilos) {
    hilo.join();
  }
  const auto todas = lineas(salida.str());
  ASSERT_EQ(todas.size(), static_cast<std::size_t>(kHilos * kPorHilo));
  for (const auto& linea : todas) {
    EXPECT_EQ(leer(linea).size(), 7U) << linea;
  }
}

}  // namespace
