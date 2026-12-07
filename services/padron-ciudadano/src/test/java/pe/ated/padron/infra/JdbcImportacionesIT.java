package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataIntegrityViolationException;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Importacion;
import pe.ated.padron.domain.Importacion.ErrorFila;
import pe.ated.padron.domain.Importacion.Estado;

class JdbcImportacionesIT extends BaseDeDatosIT {

  @Autowired private ImportacionesRepositorio importaciones;

  @Test
  void guardaYRecuperaUnaImportacionConSusErrores() {
    Importacion nueva =
        Importacion.nueva(
            UUID.randomUUID(),
            Fuente.MINAGRI,
            120,
            2,
            List.of(
                new ErrorFila(7, "falta el campo nombres"),
                new ErrorFila(31, "el campo apellido_paterno tiene más de 100 caracteres")),
            Datos.AHORA);

    importaciones.crear(nueva);

    assertThat(importaciones.buscar(nueva.id())).contains(nueva);
  }

  @Test
  void unaImportacionNuevaEstaPendiente() {
    Importacion nueva = Datos.importacion(Fuente.MINSA, Datos.AHORA);
    importaciones.crear(nueva);

    Importacion guardada = importaciones.buscar(nueva.id()).orElseThrow();

    assertThat(guardada.estado()).isEqualTo(Estado.PENDIENTE);
    assertThat(guardada.completadaEn()).isNull();
  }

  @Test
  void alCompletarseSeActualizanEstadoYContadores() {
    Importacion nueva = Datos.importacion(Fuente.MINSA, Datos.AHORA);
    importaciones.crear(nueva);

    Importacion completada = nueva.completada(90, 10, Datos.AHORA.plusSeconds(5));
    importaciones.actualizar(completada);

    assertThat(importaciones.buscar(nueva.id())).contains(completada);
  }

  @Test
  void buscarUnaImportacionQueNoExisteDaVacio() {
    assertThat(importaciones.buscar(UUID.randomUUID())).isEmpty();
  }

  @Test
  void lasPendientesVanDeLaMasAntiguaALaMasReciente() {
    Importacion reciente = Datos.importacion(Fuente.MINSA, Datos.AHORA.plusSeconds(60));
    Importacion antigua = Datos.importacion(Fuente.PRODUCE, Datos.AHORA);
    Importacion hecha = Datos.importacion(Fuente.MINAGRI, Datos.AHORA.plusSeconds(30));
    importaciones.crear(reciente);
    importaciones.crear(antigua);
    importaciones.crear(hecha);
    importaciones.actualizar(hecha.completada(1, 0, Datos.AHORA.plusSeconds(40)));

    assertThat(importaciones.pendientes()).containsExactly(antigua.id(), reciente.id());
  }

  @Test
  void laBaseRechazaUnaImportacionCompletadaSinFechaDeFin() {
    Importacion incoherente =
        new Importacion(
            UUID.randomUUID(),
            Fuente.MINSA,
            Estado.COMPLETADA,
            0,
            0,
            0,
            0,
            List.of(),
            Datos.AHORA,
            null);

    assertThatThrownBy(() -> importaciones.crear(incoherente))
        .isInstanceOf(DataIntegrityViolationException.class);
  }
}
