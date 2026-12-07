package pe.ated.padron.application.fuentes;

import java.nio.charset.StandardCharsets;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Optional;
import pe.ated.padron.domain.Fuente;

/** Lector con el catálogo real del INEI y un reloj fijo, para que las pruebas no dependan de hoy. */
final class LectorDePrueba {

  static final Clock RELOJ = Clock.fixed(Instant.parse("2026-12-06T12:00:00Z"), ZoneOffset.UTC);
  static final CatalogoUbigeo UBIGEOS = CatalogoUbigeo.cargar();
  static final LectorFuentes LECTOR = new LectorFuentes(UBIGEOS, RELOJ);

  static final String CABECERA_MINSA =
      "id_registro,dni,nombres,apellido_paterno,apellido_materno,fecha_nacimiento,sexo,"
          + "ubigeo_domicilio";
  static final String CABECERA_MINAGRI =
      "CODIGO;NRO_DOCUMENTO;APELLIDOS;NOMBRES;FEC_NACIMIENTO;DEPARTAMENTO;PROVINCIA;DISTRITO;"
          + "CULTIVO;HECTAREAS;CELULAR;CORREO";
  static final String CABECERA_PRODUCE =
      "cod_administrado|tipo_documento|num_documento|ape_paterno|ape_materno|nombres|fec_nac|"
          + "sexo|cod_ubigeo|actividad";

  private LectorDePrueba() {}

  /** Lee un CSV con la cabecera y las filas dadas, declarando la fuente. */
  static ResultadoParseo leer(Fuente fuente, String cabecera, String... filas) {
    String csv = cabecera + "\n" + String.join("\n", filas) + "\n";
    return LECTOR.leer(csv.getBytes(StandardCharsets.UTF_8), Optional.of(fuente));
  }

  static ResultadoParseo minsa(String... filas) {
    return leer(Fuente.MINSA, CABECERA_MINSA, filas);
  }

  static ResultadoParseo minagri(String... filas) {
    return leer(Fuente.MINAGRI, CABECERA_MINAGRI, filas);
  }

  static ResultadoParseo produce(String... filas) {
    return leer(Fuente.PRODUCE, CABECERA_PRODUCE, filas);
  }
}
