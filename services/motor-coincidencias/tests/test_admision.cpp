#include "api/admision.hpp"

#include <gtest/gtest.h>

#include <algorithm>
#include <atomic>
#include <optional>
#include <thread>
#include <utility>
#include <vector>

namespace {

using motor::api::Admision;

TEST(Admision, DaHastaElLimiteYRechazaElSiguiente) {
  Admision admision(2);
  auto primero = admision.pedir_turno();
  auto segundo = admision.pedir_turno();
  EXPECT_TRUE(primero.has_value());
  EXPECT_TRUE(segundo.has_value());
  EXPECT_FALSE(admision.pedir_turno().has_value());
  EXPECT_EQ(admision.en_curso(), 2u);
}

TEST(Admision, AlTerminarUnTurnoSeLiberaSuCupo) {
  Admision admision(1);
  {
    auto turno = admision.pedir_turno();
    ASSERT_TRUE(turno.has_value());
    EXPECT_FALSE(admision.pedir_turno().has_value());
  }
  EXPECT_EQ(admision.en_curso(), 0u);
  EXPECT_TRUE(admision.pedir_turno().has_value());
}

TEST(Admision, UnTurnoMovidoSeDevuelveUnaSolaVez) {
  Admision admision(2);
  {
    auto turno = admision.pedir_turno();
    ASSERT_TRUE(turno.has_value());
    Admision::Turno movido(std::move(*turno));
    turno.reset();  // el original ya no devuelve nada
    EXPECT_EQ(admision.en_curso(), 1u);
  }
  EXPECT_EQ(admision.en_curso(), 0u);
}

TEST(Admision, ElLimitePorDefectoEsElNumeroDeNucleosYAlMenosUno) {
  const auto limite = motor::api::limite_agrupar_por_defecto();
  EXPECT_GE(limite, 1u);
  if (std::thread::hardware_concurrency() > 0) {
    EXPECT_EQ(limite, std::thread::hardware_concurrency());
  }
}

// Varios hilos compiten por 3 turnos: nunca hay mas de 3 dentro a la vez y al
// final no queda ninguno tomado. Con TSan, ademas, sin carreras de datos.
TEST(Admision, ConVariosHilosNuncaSuperaElLimite) {
  constexpr std::size_t kLimite = 3;
  Admision admision(kLimite);
  std::atomic<std::size_t> dentro{0};
  std::atomic<std::size_t> maximo{0};
  std::atomic<std::size_t> concedidos{0};

  std::vector<std::thread> hilos;
  for (int h = 0; h < 8; ++h) {
    hilos.emplace_back([&] {
      for (int i = 0; i < 2000; ++i) {
        const auto turno = admision.pedir_turno();
        if (!turno) {
          continue;
        }
        concedidos.fetch_add(1);
        const auto ahora = dentro.fetch_add(1) + 1;
        auto visto = maximo.load();
        while (ahora > visto && !maximo.compare_exchange_weak(visto, ahora)) {
        }
        dentro.fetch_sub(1);
      }
    });
  }
  for (auto& hilo : hilos) {
    hilo.join();
  }
  EXPECT_LE(maximo.load(), kLimite);
  EXPECT_GT(concedidos.load(), 0u);
  EXPECT_EQ(admision.en_curso(), 0u);
}

}  // namespace
