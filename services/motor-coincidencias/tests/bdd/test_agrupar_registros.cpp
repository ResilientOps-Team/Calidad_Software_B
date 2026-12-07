// Escenarios de features/agrupar_registros.feature (MOT-10), uno por TEST_F.
// El comentario "// Escenario:" de cada prueba repite el titulo exacto del
// .feature: la prueba bdd_trazabilidad lo exige. Los pasos del fixture
// (dado_, cuando_, entonces_) siguen el texto de los pasos de Gherkin.

#include <gtest/gtest.h>

#include <algorithm>
#include <initializer_list>
#include <optional>
#include <string>
#include <utility>
#include <vector>

#include "application/casos.hpp"

namespace {

using motor::dominio::RegistroPersona;

// Una fila de la tabla de los registros; "" es una celda vacia (campo ausente).
struct Fila {
  std::string id;
  std::string nombres;
  std::string apellido_paterno;
  std::string apellido_materno;
  std::string fecha_nacimiento;
};

std::optional<std::string> celda(const std::string& valor) {
  if (valor.empty()) {
    return std::nullopt;
  }
  return valor;
}

std::pair<std::string, std::string> ordenado(std::string a, std::string b) {
  if (b < a) {
    std::swap(a, b);
  }
  return {std::move(a), std::move(b)};
}

class AgruparRegistros : public ::testing::Test {
 protected:
  // Antecedentes: Dado un umbral de coincidencia de 0.92
  static constexpr double kUmbral = 0.92;

  void dado_los_registros(std::initializer_list<Fila> filas) {
    for (const auto& fila : filas) {
      registros_.push_back(RegistroPersona{fila.id, fila.nombres, fila.apellido_paterno,
                                           celda(fila.apellido_materno),
                                           celda(fila.fecha_nacimiento)});
    }
  }

  void cuando_agrupo_los_registros() {
    resultado_ = motor::aplicacion::agrupar(registros_, kUmbral);
  }

  void cuando_comparo_los_dos_registros() {
    ASSERT_EQ(registros_.size(), 2U);
    comparacion_ = motor::aplicacion::comparar(registros_[0], registros_[1]);
  }

  void entonces_forman_un_grupo(std::vector<std::string> ids) {
    std::sort(ids.begin(), ids.end());
    const auto& grupos = resultado_.grupos;
    EXPECT_NE(std::find(grupos.begin(), grupos.end(), ids), grupos.end())
        << "no hay un grupo con exactamente esos registros";
  }

  void entonces_no_se_forma_ningun_grupo() {
    EXPECT_TRUE(resultado_.grupos.empty());
    EXPECT_TRUE(resultado_.pares.empty());
  }

  void entonces_el_par_tiene_score(double score) {
    ASSERT_EQ(resultado_.pares.size(), 1U);
    EXPECT_DOUBLE_EQ(resultado_.pares.front().score, score);
  }

  void entonces_los_pares_sobre_el_umbral_son(
      std::vector<std::pair<std::string, std::string>> esperados) {
    std::vector<std::pair<std::string, std::string>> obtenidos;
    for (const auto& par : resultado_.pares) {
      obtenidos.push_back(ordenado(par.a, par.b));
    }
    for (auto& par : esperados) {
      par = ordenado(par.first, par.second);
    }
    std::sort(obtenidos.begin(), obtenidos.end());
    std::sort(esperados.begin(), esperados.end());
    EXPECT_EQ(obtenidos, esperados);
  }

  void entonces_el_score_total_es(double score) {
    EXPECT_DOUBLE_EQ(comparacion_.total, score);
  }

  void entonces_el_apellido_materno_no_se_compara() {
    EXPECT_FALSE(comparacion_.apellido_materno.has_value());
  }

 private:
  std::vector<RegistroPersona> registros_;
  motor::dominio::ResultadoAgrupacion resultado_;
  motor::aplicacion::Comparacion comparacion_;
};

// Escenario: La misma persona escrita con y sin tildes en dos ministerios queda en un grupo
TEST_F(AgruparRegistros, MismaPersonaConYSinTildesQuedaEnUnGrupo) {
  dado_los_registros({
      {"MINSA-000123", "José", "Quispe", "Mamani", "1985-03-14"},
      {"PRODUCE-000077", "JOSE", "QUISPE", "MAMANÍ", "1985-03-14"},
  });
  cuando_agrupo_los_registros();
  entonces_forman_un_grupo({"MINSA-000123", "PRODUCE-000077"});
  entonces_el_par_tiene_score(1.0);
}

// Escenario: Una errata en el apellido materno se tolera
TEST_F(AgruparRegistros, UnaErrataEnElMaternoSeTolera) {
  dado_los_registros({
      {"MINSA-0001", "María Elena", "Huamán", "Ccori", "1990-07-02"},
      {"SIS-0001", "MARIA ELENA", "HUAMAN", "CCORY", "1990-07-02"},
  });
  cuando_agrupo_los_registros();
  entonces_forman_un_grupo({"MINSA-0001", "SIS-0001"});
  entonces_el_par_tiene_score(0.9733);
}

// Escenario: Dos personas distintas con la misma inicial y el mismo año no se agrupan
TEST_F(AgruparRegistros, DosPersonasDistintasDelMismoBloqueNoSeAgrupan) {
  dado_los_registros({
      {"MINSA-0002", "Rosa", "Flores", "Ccahuana", "1990-07-02"},
      {"SIS-0002", "Carlos", "Fernández", "Ticona", "1990-07-02"},
  });
  cuando_comparo_los_dos_registros();
  entonces_el_score_total_es(0.4861);
  cuando_agrupo_los_registros();
  entonces_no_se_forma_ningun_grupo();
}

// Escenario: Sin apellido materno se compara con los demás campos
TEST_F(AgruparRegistros, SinMaternoSeComparaConLosDemasCampos) {
  dado_los_registros({
      {"MINSA-0003", "Rosa", "Flores", "Ccahuana", "1990-07-02"},
      {"MIDIS-0003", "ROSA", "FLORES", "", "1990-07-02"},
  });
  cuando_comparo_los_dos_registros();
  entonces_el_apellido_materno_no_se_compara();
  cuando_agrupo_los_registros();
  entonces_forman_un_grupo({"MINSA-0003", "MIDIS-0003"});
}

// Escenario: Los grupos son transitivos aunque los extremos no lleguen al umbral
TEST_F(AgruparRegistros, LosGruposSonTransitivos) {
  dado_los_registros({
      {"MINSA-0004", "Juan Carlos", "Quispe", "Mamani", "1985-03-14"},
      {"SIS-0004", "Juan Carlos", "Quispe", "Mam", "1985-03-14"},
      {"MIDIS-0004", "Juan", "Quispe", "Mam", "1985-03-14"},
  });
  cuando_agrupo_los_registros();
  entonces_forman_un_grupo({"MINSA-0004", "SIS-0004", "MIDIS-0004"});
  entonces_los_pares_sobre_el_umbral_son({{"MINSA-0004", "SIS-0004"}, {"MIDIS-0004", "SIS-0004"}});
}

// Escenario: Un registro sin fecha de nacimiento se compara con los de su inicial
TEST_F(AgruparRegistros, SinFechaSeComparaConLosDeSuInicial) {
  dado_los_registros({
      {"MINSA-0005", "Rosa", "Flores", "Ccahuana", "1990-07-02"},
      {"SIS-0005", "ROSA", "FLORES", "CCAHUANA", ""},
  });
  cuando_agrupo_los_registros();
  entonces_forman_un_grupo({"MINSA-0005", "SIS-0005"});
}

// Escenario: Límite conocido, con distinto año de nacimiento no se comparan
TEST_F(AgruparRegistros, LimiteConDistintoAnioNoSeComparan) {
  dado_los_registros({
      {"MINSA-0006", "Rosa", "Flores", "Ccahuana", "1990-07-02"},
      {"SIS-0006", "ROSA", "FLORES", "CCAHUANA", "1991-07-02"},
  });
  cuando_agrupo_los_registros();
  entonces_no_se_forma_ningun_grupo();
}

// Escenario: Límite conocido, una errata en la inicial del apellido paterno no se detecta
TEST_F(AgruparRegistros, LimiteErrataEnLaInicialDelPaternoNoSeDetecta) {
  dado_los_registros({
      {"MINSA-0007", "José", "Quispe", "Mamani", "1985-03-14"},
      {"SIS-0007", "José", "Wuispe", "Mamani", "1985-03-14"},
  });
  cuando_comparo_los_dos_registros();
  entonces_el_score_total_es(0.963);
  cuando_agrupo_los_registros();
  entonces_no_se_forma_ningun_grupo();
}

}  // namespace
