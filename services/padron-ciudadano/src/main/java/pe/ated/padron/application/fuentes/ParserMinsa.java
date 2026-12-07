package pe.ated.padron.application.fuentes;

import java.time.Clock;
import java.time.format.DateTimeFormatter;
import java.util.Set;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.SeparadorApellidos.Apellidos;

/**
 * MINSA: separado por comas, UTF-8, un nombre en cada columna ({@code apellido_paterno} y
 * {@code apellido_materno}), fecha {@code 1985-03-14} y ubigeo como código de seis dígitos.
 *
 * <pre>
 * id_registro,dni,nombres,apellido_paterno,apellido_materno,fecha_nacimiento,sexo,ubigeo_domicilio
 * </pre>
 */
final class ParserMinsa extends ParserFuente {

  ParserMinsa(CatalogoUbigeo ubigeos, Clock reloj) {
    super(
        Fuente.MINSA,
        ',',
        Set.of(
            "id_registro",
            "dni",
            "nombres",
            "apellido_paterno",
            "apellido_materno",
            "fecha_nacimiento",
            "ubigeo_domicilio"),
        ubigeos,
        reloj);
  }

  @Override
  RegistroFuente convertir(Fila fila) throws FilaInvalidaException {
    Set<String> inconsistencias = nuevasInconsistencias();
    String codigo = TextoCsv.limpiar(fila.crudo("id_registro"));
    if (codigo == null) {
      throw new FilaInvalidaException("falta el id_registro");
    }
    String dni = dni(fila.crudo("dni"), inconsistencias);
    String nombres = nombre(fila.crudo("nombres"), "nombres", true, inconsistencias);
    Apellidos apellidos =
        apellidos(fila.crudo("apellido_paterno"), fila.crudo("apellido_materno"), inconsistencias);
    var fecha =
        fecha(fila.crudo("fecha_nacimiento"), DateTimeFormatter.ISO_LOCAL_DATE, inconsistencias);
    String ubigeo = ubigeo(fila.crudo("ubigeo_domicilio"), inconsistencias);
    return new RegistroFuente(
        Fuente.MINSA,
        codigo,
        dni,
        nombres,
        apellidos.paterno(),
        apellidos.materno(),
        fecha,
        ubigeo,
        null,
        fila.datos(),
        inconsistencias);
  }
}
