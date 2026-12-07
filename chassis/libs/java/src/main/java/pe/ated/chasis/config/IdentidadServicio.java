package pe.ated.chasis.config;

import java.io.IOException;
import java.io.InputStream;
import java.util.Map;
import java.util.Properties;

/**
 * Quién es el servicio: nombre, versión y nodo. Son los tres datos que acompañan a cada log y a la
 * respuesta de {@code /health} (estándares de logs y de salud del chasis).
 *
 * <p>Se leen de las variables de entorno {@code ATED_SERVICE_NAME}, {@code ATED_SERVICE_VERSION} y
 * {@code ATED_NODO}. Si no hay versión en el entorno se usa la del build
 * ({@code META-INF/build-info.properties}).
 */
public record IdentidadServicio(String servicio, String version, String nodo) {

  /** Valor cuando una variable no está definida. */
  public static final String DESCONOCIDO = "desconocido";

  private static final String RECURSO_BUILD_INFO = "META-INF/build-info.properties";

  public IdentidadServicio {
    servicio = valorOPorDefecto(servicio);
    version = valorOPorDefecto(version);
    nodo = valorOPorDefecto(nodo);
  }

  /** Lee la identidad de un mapa de variables de entorno. */
  public static IdentidadServicio desdeEntorno(Map<String, String> entorno, String versionBuild) {
    String version = entorno.get("ATED_SERVICE_VERSION");
    if (version == null || version.isBlank()) {
      version = versionBuild;
    }
    return new IdentidadServicio(
        entorno.get("ATED_SERVICE_NAME"), version, entorno.get("ATED_NODO"));
  }

  /** Lee la identidad del entorno real del proceso y de la versión del build. */
  public static IdentidadServicio cargar() {
    return desdeEntorno(System.getenv(), versionDelBuild());
  }

  /** Versión del build ({@code build.version} de {@code build-info.properties}), o {@code null}. */
  public static String versionDelBuild() {
    try (InputStream flujo =
        IdentidadServicio.class.getClassLoader().getResourceAsStream(RECURSO_BUILD_INFO)) {
      if (flujo == null) {
        return null;
      }
      Properties propiedades = new Properties();
      propiedades.load(flujo);
      return propiedades.getProperty("build.version");
    } catch (IOException e) {
      return null;
    }
  }

  private static String valorOPorDefecto(String valor) {
    return valor == null || valor.isBlank() ? DESCONOCIDO : valor.strip();
  }
}
