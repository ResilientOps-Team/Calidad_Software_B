#include "domain/comparador.hpp"

#include <gtest/gtest.h>

namespace {

using motor::dominio::comparar;
using motor::dominio::RegistroPersona;

constexpr double kTolerancia = 1e-4;

// Ejemplo "misma-persona" del contrato (api/openapi.yaml).
TEST(Comparar, MismaPersonaConYSinTildes) {
  const RegistroPersona a{"MINSA-000123", "José", "Núñez", "Quispe", "1985-03-14"};
  const RegistroPersona b{"MINAGRI-004571", "JOSE", "NUNEZ", "QUISPE", "1985-03-14"};
  const auto r = comparar(a, b);
  EXPECT_NEAR(r.nombres, 1.0, kTolerancia);
  EXPECT_NEAR(r.apellido_paterno, 0.8933, kTolerancia);
  ASSERT_TRUE(r.apellido_materno.has_value());
  EXPECT_NEAR(*r.apellido_materno, 1.0, kTolerancia);
  EXPECT_NEAR(r.total, 0.9644, kTolerancia);
}

// Ejemplo "materno-ausente": el campo no se compara y no entra en el total.
TEST(Comparar, MaternoAusenteNoEntraEnElTotal) {
  const RegistroPersona a{"MINSA-000123", "José", "Quispe", "Mamani", "1985-03-14"};
  const RegistroPersona b{"PRODUCE-000077", "JOSE", "QUISPE", std::nullopt, std::nullopt};
  const auto r = comparar(a, b);
  EXPECT_FALSE(r.apellido_materno.has_value());
  EXPECT_NEAR(r.total, 1.0, kTolerancia);
}

// Ejemplo "personas-distintas".
TEST(Comparar, PersonasDistintas) {
  const RegistroPersona a{"MINSA-000456", "Rosa", "Flores", "Ccahuana", "1990-07-02"};
  const RegistroPersona b{"MINAGRI-009901", "CARLOS", "HUAMAN", "TICONA", "1978-11-20"};
  const auto r = comparar(a, b);
  EXPECT_NEAR(r.nombres, 0.4444, kTolerancia);
  EXPECT_NEAR(r.apellido_paterno, 0.0, kTolerancia);
  ASSERT_TRUE(r.apellido_materno.has_value());
  EXPECT_NEAR(*r.apellido_materno, 0.5139, kTolerancia);
  EXPECT_NEAR(r.total, 0.3194, kTolerancia);
}

TEST(Comparar, NormalizaAntesDeComparar) {
  const RegistroPersona a{"A1", "  maría   elena ", "Dela Cruz", std::nullopt, std::nullopt};
  const RegistroPersona b{"B1", "MARIA ELENA", "DE LA CRUZ", std::nullopt, std::nullopt};
  const auto r = comparar(a, b);
  EXPECT_NEAR(r.nombres, 1.0, kTolerancia);
  EXPECT_NEAR(r.apellido_paterno, 1.0, kTolerancia);
  EXPECT_NEAR(r.total, 1.0, kTolerancia);
}

TEST(Comparar, EsSimetrica) {
  const RegistroPersona a{"A1", "Rosa", "Flores", "Ccahuana", std::nullopt};
  const RegistroPersona b{"B1", "ROSA", "FLOREZ", "CCAHUANA", std::nullopt};
  const auto ab = comparar(a, b);
  const auto ba = comparar(b, a);
  EXPECT_DOUBLE_EQ(ab.total, ba.total);
  EXPECT_DOUBLE_EQ(ab.apellido_paterno, ba.apellido_paterno);
}

TEST(Comparar, LaFechaNoEntraEnElScore) {
  const RegistroPersona a{"A1", "Rosa", "Flores", std::nullopt, "1990-07-02"};
  const RegistroPersona b{"B1", "ROSA", "FLORES", std::nullopt, "1931-01-01"};
  const auto r = comparar(a, b);
  EXPECT_NEAR(r.total, 1.0, kTolerancia);
}

// MOT-17: comparar_normalizados debe dar exactamente lo mismo que comparar.
TEST(CompararNormalizados, CoincideConCompararEnElEjemploDelContrato) {
  const RegistroPersona a{"MINSA-000123", "José", "Núñez", "Quispe", "1985-03-14"};
  const RegistroPersona b{"MINAGRI-004571", "JOSE", "NUNEZ", "QUISPE", "1985-03-14"};
  const auto esperado = comparar(a, b);
  const auto r = comparar_normalizados(normalizar_registro(a), normalizar_registro(b));
  EXPECT_DOUBLE_EQ(r.total, esperado.total);
  EXPECT_DOUBLE_EQ(r.nombres, esperado.nombres);
  EXPECT_DOUBLE_EQ(r.apellido_paterno, esperado.apellido_paterno);
  ASSERT_TRUE(r.apellido_materno.has_value());
  EXPECT_DOUBLE_EQ(*r.apellido_materno, *esperado.apellido_materno);
}

TEST(CompararNormalizados, MaternoAusenteNoEntraEnElTotal) {
  const RegistroPersona a{"A1", "José", "Quispe", "Mamani", std::nullopt};
  const RegistroPersona b{"B1", "JOSE", "QUISPE", std::nullopt, std::nullopt};
  const auto r = comparar_normalizados(normalizar_registro(a), normalizar_registro(b));
  EXPECT_FALSE(r.apellido_materno.has_value());
  EXPECT_NEAR(r.total, 1.0, kTolerancia);
}

TEST(NormalizarRegistro, NormalizaCadaCampo) {
  const RegistroPersona r{"A1", "  maría   elena ", "Dela Cruz", "Núñez", "1990-01-01"};
  const auto n = normalizar_registro(r);
  EXPECT_EQ(n.nombres, "MARIA ELENA");
  EXPECT_EQ(n.apellido_paterno, "DE LA CRUZ");
  ASSERT_TRUE(n.apellido_materno.has_value());
  EXPECT_EQ(*n.apellido_materno, "NUÑEZ");
}

}  // namespace
