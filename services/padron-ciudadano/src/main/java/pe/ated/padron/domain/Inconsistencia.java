package pe.ated.padron.domain;

/**
 * Problemas que se detectan al limpiar una fila. Se guardan con cada registro y alimentan
 * {@code GET /calidad-datos}. Los nombres son parte del contrato de ese reporte.
 */
public final class Inconsistencia {

  public static final String DNI_FALTANTE = "dni_faltante";
  public static final String DNI_SIN_CEROS = "dni_sin_ceros";
  public static final String DOCUMENTO_NO_DNI = "documento_no_dni";
  public static final String FECHA_FALTANTE = "fecha_faltante";
  public static final String APELLIDO_MATERNO_FALTANTE = "apellido_materno_faltante";
  public static final String APELLIDOS_JUNTOS = "apellidos_juntos";
  public static final String ESPACIOS_EXTRA = "espacios_extra";
  public static final String UBIGEO_FALTANTE = "ubigeo_faltante";
  public static final String UBIGEO_DESCONOCIDO = "ubigeo_desconocido";
  public static final String CORREO_INVALIDO = "correo_invalido";
  public static final String CELULAR_INVALIDO = "celular_invalido";
  public static final String HECTAREAS_INVALIDAS = "hectareas_invalidas";
  public static final String PRODUCTOR_INCOMPLETO = "productor_incompleto";

  private Inconsistencia() {}
}
