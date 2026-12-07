package pe.ated.padron.infra;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.time.LocalDate;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataIntegrityViolationException;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;
import pe.ated.padron.domain.Ciudadano;
import pe.ated.padron.domain.CiudadanoGuardado;
import pe.ated.padron.domain.DniDuplicadoException;

class JdbcCiudadanosIT extends BaseDeDatosIT {

  @Autowired private CiudadanosRepositorio ciudadanos;
  @Autowired private UnidadDeTrabajo unidad;

  @Test
  void guardaYRecuperaUnaPersona() {
    Ciudadano ana = Datos.ciudadano("42388604", "ANA MARIA", "TORRES", Datos.NACIMIENTO);

    ciudadanos.crear(ana, Datos.AHORA);

    assertThat(ciudadanos.buscar(ana.id()))
        .contains(new CiudadanoGuardado(ana, Datos.AHORA));
    assertThat(ciudadanos.buscarPorDni("42388604")).contains(new CiudadanoGuardado(ana, Datos.AHORA));
  }

  @Test
  void guardaMuchasPersonasDeUnaVezEnVariosLotes() {
    // Más de un lote (JdbcCiudadanos.TAMANO_LOTE) para probar también el corte entre lotes.
    List<Ciudadano> tanda =
        java.util.stream.IntStream.range(0, 2_500)
            .mapToObj(i -> Datos.ciudadano("%08d".formatted(30_000_000 + i), "P" + i, "SOTO", null))
            .toList();

    ciudadanos.crearTodas(tanda, Datos.AHORA);

    assertThat(jdbc.queryForObject("SELECT count(*) FROM ciudadanos", Long.class)).isEqualTo(2_500);
    assertThat(ciudadanos.buscar(tanda.get(2_499).id()))
        .contains(new CiudadanoGuardado(tanda.get(2_499), Datos.AHORA));
  }

  @Test
  void unDniRepetidoDentroDeLaTandaEsDuplicadoYNoDejaNada() {
    List<Ciudadano> tanda =
        List.of(
            Datos.ciudadano("42388604", "ANA", "TORRES", null),
            Datos.ciudadano("10000001", "LUIS", "SOTO", null),
            Datos.ciudadano("42388604", "ANITA", "TORRES", null));

    assertThatThrownBy(() -> unidad.ejecutar(() -> {
          ciudadanos.crearTodas(tanda, Datos.AHORA);
          return null;
        }))
        .isInstanceOf(DniDuplicadoException.class);

    assertThat(jdbc.queryForObject("SELECT count(*) FROM ciudadanos", Long.class)).isZero();
  }

  @Test
  void unaPersonaSinDatosOpcionalesSeGuardaConNulos() {
    Ciudadano minima = new Ciudadano(UUID.randomUUID(), null, "LUIS", "PEREZ", null, null, null);

    ciudadanos.crear(minima, Datos.AHORA);

    assertThat(ciudadanos.buscar(minima.id())).contains(new CiudadanoGuardado(minima, Datos.AHORA));
  }

  @Test
  void buscarLoQueNoExisteDaVacio() {
    assertThat(ciudadanos.buscar(UUID.randomUUID())).isEmpty();
    assertThat(ciudadanos.buscarPorDni("00000001")).isEmpty();
  }

  @Test
  void dosPersonasNoPuedenTenerElMismoDni() {
    ciudadanos.crear(Datos.ciudadano("42388604", "ANA", "TORRES", Datos.NACIMIENTO), Datos.AHORA);
    Ciudadano otra = Datos.ciudadano("42388604", "LUCIA", "RIOS", Datos.NACIMIENTO);

    assertThatThrownBy(() -> ciudadanos.crear(otra, Datos.AHORA))
        .isInstanceOf(DniDuplicadoException.class)
        .hasMessageNotContaining("42388604");

    assertThat(jdbc.queryForObject("SELECT count(*) FROM ciudadanos", Long.class)).isEqualTo(1);
  }

  @Test
  void variasPersonasSinDniConviven() {
    ciudadanos.crear(Datos.ciudadano(null, "ANA", "TORRES", Datos.NACIMIENTO), Datos.AHORA);
    ciudadanos.crear(Datos.ciudadano(null, "LUCIA", "RIOS", Datos.NACIMIENTO), Datos.AHORA);

    assertThat(jdbc.queryForObject("SELECT count(*) FROM ciudadanos", Long.class)).isEqualTo(2);
  }

  @Test
  void laBaseRechazaUnDniQueNoTieneOchoDigitos() {
    assertThatThrownBy(
            () ->
                jdbc.update(
                    "INSERT INTO ciudadanos (id, dni, nombres, apellido_paterno, creado_en) "
                        + "VALUES (?, '123', 'ANA', 'TORRES', now())",
                    UUID.randomUUID()))
        .isInstanceOf(DataIntegrityViolationException.class);
  }

  @Test
  void actualizaLosDatosDeUnaPersona() {
    Ciudadano sinDni = Datos.ciudadano(null, "ANA", "TORRES", null);
    ciudadanos.crear(sinDni, Datos.AHORA);

    Ciudadano completa =
        new Ciudadano(
            sinDni.id(), "42388604", "ANA MARIA", "TORRES", "RAMOS", Datos.NACIMIENTO, "150101");
    ciudadanos.actualizar(completa);

    assertThat(ciudadanos.buscar(sinDni.id())).contains(new CiudadanoGuardado(completa, Datos.AHORA));
  }

  @Test
  void noSePuedeActualizarConElDniDeOtraPersona() {
    ciudadanos.crear(Datos.ciudadano("42388604", "ANA", "TORRES", Datos.NACIMIENTO), Datos.AHORA);
    Ciudadano lucia = Datos.ciudadano(null, "LUCIA", "RIOS", Datos.NACIMIENTO);
    ciudadanos.crear(lucia, Datos.AHORA);

    Ciudadano conDniAjeno =
        new Ciudadano(lucia.id(), "42388604", "LUCIA", "RIOS", null, Datos.NACIMIENTO, null);

    assertThatThrownBy(() -> ciudadanos.actualizar(conDniAjeno))
        .isInstanceOf(DniDuplicadoException.class);
  }

  @Test
  void losCandidatosSonLosQueComparteDniOFechaDeNacimiento() {
    LocalDate otraFecha = LocalDate.of(1990, 7, 1);
    Ciudadano conDni = Datos.ciudadano("42388604", "ANA", "TORRES", otraFecha);
    Ciudadano mismaFecha = Datos.ciudadano(null, "ANITA", "TORES", Datos.NACIMIENTO);
    Ciudadano ajena = Datos.ciudadano("10000001", "PEDRO", "SOTO", LocalDate.of(2001, 1, 1));
    ciudadanos.crear(conDni, Datos.AHORA);
    ciudadanos.crear(mismaFecha, Datos.AHORA.plusSeconds(1));
    ciudadanos.crear(ajena, Datos.AHORA.plusSeconds(2));

    List<Ciudadano> candidatos =
        ciudadanos.candidatos(Set.of("42388604"), Set.of(Datos.NACIMIENTO));

    assertThat(candidatos).containsExactly(conDni, mismaFecha);
  }

  @Test
  void sinDnisNiFechasNoHayCandidatos() {
    ciudadanos.crear(Datos.ciudadano("42388604", "ANA", "TORRES", Datos.NACIMIENTO), Datos.AHORA);

    assertThat(ciudadanos.candidatos(Set.of(), Set.of())).isEmpty();
  }

  @Test
  void unaFechaSinPersonasNoDaCandidatos() {
    ciudadanos.crear(Datos.ciudadano("42388604", "ANA", "TORRES", Datos.NACIMIENTO), Datos.AHORA);

    assertThat(ciudadanos.candidatos(Set.of(), Set.of(LocalDate.of(1960, 1, 1)))).isEmpty();
  }
}
