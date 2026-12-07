package pe.ated.padron.application.fuentes;

import java.math.BigDecimal;
import java.time.Clock;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;
import pe.ated.padron.domain.DatosProductor;
import pe.ated.padron.domain.Fuente;
import pe.ated.padron.domain.Inconsistencia;
import pe.ated.padron.domain.RegistroFuente;
import pe.ated.padron.domain.SeparadorApellidos.Apellidos;

/**
 * MINAGRI: separado por punto y coma, UTF-8 con BOM, fin de línea CRLF, los dos apellidos juntos
 * en {@code APELLIDOS}, todo en mayúsculas, fecha {@code 14/03/1985}, ubigeo con nombres de
 * departamento, provincia y distrito, y los datos del productor (cultivo, hectáreas con coma
 * decimal, celular y correo).
 *
 * <pre>
 * CODIGO;NRO_DOCUMENTO;APELLIDOS;NOMBRES;FEC_NACIMIENTO;DEPARTAMENTO;PROVINCIA;DISTRITO;CULTIVO;
 * HECTAREAS;CELULAR;CORREO
 * </pre>
 */
final class ParserMinagri extends ParserFuente {

  private static final DateTimeFormatter FECHA = DateTimeFormatter.ofPattern("dd/MM/uuuu");
  private static final Pattern CORREO = Pattern.compile("^[^@\\s]+@[^@\\s]+$");
  private static final Pattern CELULAR = Pattern.compile("^9[0-9]{8}$");
  private static final BigDecimal MAXIMO_HECTAREAS = new BigDecimal("1000000");

  ParserMinagri(CatalogoUbigeo ubigeos, Clock reloj) {
    super(
        Fuente.MINAGRI,
        ';',
        Set.of("codigo", "nro_documento", "apellidos", "nombres", "fec_nacimiento"),
        ubigeos,
        reloj);
  }

  @Override
  RegistroFuente convertir(Fila fila) throws FilaInvalidaException {
    Set<String> inconsistencias = nuevasInconsistencias();
    String codigo = TextoCsv.limpiar(fila.crudo("codigo"));
    if (codigo == null) {
      throw new FilaInvalidaException("falta el CODIGO");
    }
    String dni = dni(fila.crudo("nro_documento"), inconsistencias);
    String nombres = nombre(fila.crudo("nombres"), "nombres", true, inconsistencias);
    Apellidos apellidos = apellidosJuntos(fila.crudo("apellidos"), inconsistencias);
    var fecha = fecha(fila.crudo("fec_nacimiento"), FECHA, inconsistencias);
    String ubigeo =
        ubigeo(
            fila.crudo("departamento"),
            fila.crudo("provincia"),
            fila.crudo("distrito"),
            inconsistencias);
    DatosProductor productor = productor(fila, ubigeo, inconsistencias);
    return new RegistroFuente(
        Fuente.MINAGRI,
        codigo,
        dni,
        nombres,
        apellidos.paterno(),
        apellidos.materno(),
        fecha,
        ubigeo,
        productor,
        fila.datos(),
        inconsistencias);
  }

  /**
   * Los datos del productor, o {@code null} si falta el cultivo o la región. La región es el
   * departamento tal como lo escribe el INEI (mayúsculas y sin tildes), igual en todas las fuentes.
   */
  private DatosProductor productor(Fila fila, String ubigeo, Set<String> inconsistencias) {
    String cultivo = TextoCsv.limpiar(fila.crudo("cultivo"));
    String region =
        ubigeo == null
            ? TextoCsv.claveDeLugar(fila.crudo("departamento"))
            : catalogo().departamento(ubigeo).orElse("");
    if (cultivo == null || region.isEmpty()) {
      inconsistencias.add(Inconsistencia.PRODUCTOR_INCOMPLETO);
      return null;
    }
    return new DatosProductor(
        cultivo.toLowerCase(Locale.ROOT),
        region,
        hectareas(fila.crudo("hectareas"), inconsistencias),
        celular(fila.crudo("celular"), inconsistencias),
        correo(fila.crudo("correo"), inconsistencias));
  }

  /** Hectáreas con coma o punto decimal ("2,50"); {@code null} si no vienen o no son creíbles. */
  private static BigDecimal hectareas(String crudo, Set<String> inconsistencias) {
    String texto = TextoCsv.limpiar(crudo);
    if (texto == null) {
      return null;
    }
    try {
      BigDecimal valor = new BigDecimal(texto.replace(',', '.'));
      if (valor.signum() >= 0 && valor.compareTo(MAXIMO_HECTAREAS) < 0) {
        return valor;
      }
    } catch (NumberFormatException e) {
      // Se anota abajo, igual que un valor fuera de rango.
    }
    inconsistencias.add(Inconsistencia.HECTAREAS_INVALIDAS);
    return null;
  }

  private static String celular(String crudo, Set<String> inconsistencias) {
    String texto = TextoCsv.limpiar(crudo);
    if (texto == null) {
      return null;
    }
    if (!CELULAR.matcher(texto).matches()) {
      inconsistencias.add(Inconsistencia.CELULAR_INVALIDO);
      return null;
    }
    return texto;
  }

  private static String correo(String crudo, Set<String> inconsistencias) {
    String texto = TextoCsv.limpiar(crudo);
    if (texto == null) {
      return null;
    }
    if (!CORREO.matcher(texto).matches()) {
      inconsistencias.add(Inconsistencia.CORREO_INVALIDO);
      return null;
    }
    return texto.toLowerCase(Locale.ROOT);
  }
}
