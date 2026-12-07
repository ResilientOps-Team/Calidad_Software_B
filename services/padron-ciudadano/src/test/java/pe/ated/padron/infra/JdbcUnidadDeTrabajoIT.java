package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;

class JdbcUnidadDeTrabajoIT extends BaseDeDatosIT {

  @Autowired private UnidadDeTrabajo unidad;
  @Autowired private CiudadanosRepositorio ciudadanos;

  private long personas() {
    return jdbc.queryForObject("SELECT count(*) FROM ciudadanos", Long.class);
  }

  @Test
  void siTodoSaleBienSeGuardaTodo() {
    int guardadas =
        unidad.ejecutar(
            () -> {
              ciudadanos.crear(Datos.ciudadano("42388604", "ANA", "TORRES", null), Datos.AHORA);
              ciudadanos.crear(Datos.ciudadano("10000001", "LUIS", "SOTO", null), Datos.AHORA);
              return 2;
            });

    assertThat(guardadas).isEqualTo(2);
    assertThat(personas()).isEqualTo(2);
  }

  @Test
  void siAlgoFallaNoSeGuardaNada() {
    assertThatThrownBy(
            () ->
                unidad.ejecutar(
                    () -> {
                      ciudadanos.crear(
                          Datos.ciudadano("42388604", "ANA", "TORRES", null), Datos.AHORA);
                      throw new IllegalStateException("falló a la mitad");
                    }))
        .isInstanceOf(IllegalStateException.class);

    assertThat(personas()).isZero();
  }
}
