package pe.ated.padron.application.fuentes;

import java.time.Clock;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Set;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Inconsistencia;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.SeparadorApellidos.Apellidos;

/**
 * PRODUCE: separado por barras verticales, normalmente en ISO-8859-1, todo en mayúsculas, fecha
 * {@code 19850314}, ubigeo como número (sin el 0 inicial) y el tipo de documento aparte.
 *
 * <pre>
 * cod_administrado|tipo_documento|num_documento|ape_paterno|ape_materno|nombres|fec_nac|sexo|
 * cod_ubigeo|actividad
 * </pre>
 */
final class ParserProduce extends ParserFuente {

  ParserProduce(CatalogoUbigeo ubigeos, Clock reloj) {
    super(
        Fuente.PRODUCE,
        '|',
        Set.of(
            "cod_administrado",
            "num_documento",
            "ape_paterno",
            "ape_materno",
            "nombres",
            "fec_nac",
            "cod_ubigeo"),
        ubigeos,
        reloj);
  }

  @Override
  RegistroFuente convertir(Fila fila) throws FilaInvalidaException {
    Set<String> inconsistencias = nuevasInconsistencias();
    String codigo = TextoCsv.limpiar(fila.crudo("cod_administrado"));
    if (codigo == null) {
      throw new FilaInvalidaException("falta el cod_administrado");
    }
    String dni = documento(fila, inconsistencias);
    String nombres = nombre(fila.crudo("nombres"), "nombres", true, inconsistencias);
    Apellidos apellidos =
        apellidos(fila.crudo("ape_paterno"), fila.crudo("ape_materno"), inconsistencias);
    var fecha = fecha(fila.crudo("fec_nac"), DateTimeFormatter.BASIC_ISO_DATE, inconsistencias);
    String ubigeo = ubigeo(fila.crudo("cod_ubigeo"), inconsistencias);
    return new RegistroFuente(
        Fuente.PRODUCE,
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

  /** Solo el documento de tipo DNI (o sin tipo) es un DNI; un carné de extranjería no lo es. */
  private String documento(Fila fila, Set<String> inconsistencias) throws FilaInvalidaException {
    String tipo = TextoCsv.limpiar(fila.crudo("tipo_documento"));
    if (tipo != null && !tipo.toUpperCase(Locale.ROOT).equals("DNI")) {
      inconsistencias.add(Inconsistencia.DOCUMENTO_NO_DNI);
      return null;
    }
    return dni(fila.crudo("num_documento"), inconsistencias);
  }
}
