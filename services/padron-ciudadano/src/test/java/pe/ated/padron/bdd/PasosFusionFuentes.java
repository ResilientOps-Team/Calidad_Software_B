package pe.ated.padron.bdd;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyDouble;
import static org.mockito.ArgumentMatchers.anyList;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import io.cucumber.java.es.Cuando;
import io.cucumber.java.es.Dado;
import io.cucumber.java.es.Entonces;
import io.cucumber.java.es.Y;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import pe.ated.padron.domain.Consolidacion;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.MotorCoincidencias;
import pe.ated.padron.domain.MotorCoincidencias.ParSimilar;
import pe.ated.padron.domain.PoliticaFusion;
import pe.ated.padron.domain.RegistroFuente;

/** Pasos del escenario BDD de fusión entre fuentes (PAD-16). */
public class PasosFusionFuentes {

  private final List<RegistroFuente> lote = new ArrayList<>();
  private final MotorCoincidencias motor = mock(MotorCoincidencias.class);
  private Consolidacion resultado;

  @Dado("un registro de MINSA con DNI {string} y nombres {string} apellido {string}")
  public void registroMinsaConDni(String dni, String nombres, String apellido) {
    lote.add(registro(Fuente.MINSA, "MINSA-" + lote.size(), dni, nombres, apellido, LocalDate.of(1985, 3, 14)));
  }

  @Y("un registro de PRODUCE con DNI {string} y nombres {string} apellido {string}")
  public void registroProduceConDni(String dni, String nombres, String apellido) {
    lote.add(
        registro(Fuente.PRODUCE, "PRODUCE-" + lote.size(), dni, nombres, apellido, LocalDate.of(1985, 3, 14)));
  }

  @Y("un registro de MINAGRI sin DNI con nombres {string} apellido {string} nacido el {string}")
  public void registroMinagriSinDni(String nombres, String apellido, String fecha) {
    lote.add(
        registro(
            Fuente.MINAGRI, "MINAGRI-" + lote.size(), null, nombres, apellido, LocalDate.parse(fecha)));
  }

  @Y("el motor reporta similitud {double} entre esos registros")
  public void motorReportaSimilitud(double score) {
    when(motor.agrupar(anyList(), anyDouble()))
        .thenReturn(List.of(new ParSimilar("n0", "n1", score)));
  }

  @Cuando("se consolidan las fuentes")
  public void seConsolidanLasFuentes() {
    resultado = new PoliticaFusion(motor).consolidar(lote, List.of());
  }

  @Entonces("queda {int} ciudadano")
  public void quedaCiudadano(int cantidad) {
    assertThat(resultado.grupos()).hasSize(cantidad);
  }

  @Y("el ciudadano conserva el linaje de las fuentes MINSA y PRODUCE")
  public void linajeMinsaProduce() {
    assertLinaje(EnumSet.of(Fuente.MINSA, Fuente.PRODUCE));
  }

  @Y("el ciudadano conserva el linaje de las fuentes MINSA y MINAGRI")
  public void linajeMinsaMinagri() {
    assertLinaje(EnumSet.of(Fuente.MINSA, Fuente.MINAGRI));
  }

  private void assertLinaje(Set<Fuente> esperadas) {
    assertThat(resultado.grupos()).hasSize(1);
    Set<Fuente> fuentes =
        EnumSet.copyOf(
            resultado.grupos().get(0).registros().stream()
                .map(RegistroFuente::fuente)
                .collect(java.util.stream.Collectors.toSet()));
    assertThat(fuentes).isEqualTo(esperadas);
  }

  private static RegistroFuente registro(
      Fuente fuente, String codigo, String dni, String nombres, String apellido, LocalDate fecha) {
    return new RegistroFuente(
        fuente, codigo, dni, nombres, apellido, null, fecha, null, null, Map.of(), Set.of());
  }
}
