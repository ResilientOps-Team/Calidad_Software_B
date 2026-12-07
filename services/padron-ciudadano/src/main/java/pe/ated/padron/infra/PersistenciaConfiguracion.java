package pe.ated.padron.infra;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import pe.ated.chasis.salud.ComprobacionSalud;
import pe.ated.padron.application.puertos.CalidadRepositorio;
import pe.ated.padron.application.puertos.CiudadanosRepositorio;
import pe.ated.padron.application.puertos.ImportacionesRepositorio;
import pe.ated.padron.application.puertos.ProductoresRepositorio;
import pe.ated.padron.application.puertos.RegistrosRepositorio;
import pe.ated.padron.application.puertos.UnidadDeTrabajo;

/** Conecta los puertos de persistencia con sus implementaciones JDBC. */
@Configuration(proxyBeanMethods = false)
public class PersistenciaConfiguracion {

  @Bean
  public ImportacionesRepositorio importaciones(JdbcTemplate jdbc, ObjectMapper json) {
    return new JdbcImportaciones(jdbc, json);
  }

  @Bean
  public RegistrosRepositorio registros(JdbcTemplate jdbc, ObjectMapper json) {
    return new JdbcRegistros(jdbc, json);
  }

  @Bean
  public CiudadanosRepositorio ciudadanos(JdbcTemplate jdbc) {
    return new JdbcCiudadanos(jdbc);
  }

  @Bean
  public ProductoresRepositorio productores(JdbcTemplate jdbc) {
    return new JdbcProductores(jdbc);
  }

  @Bean
  public CalidadRepositorio calidad(JdbcTemplate jdbc) {
    return new JdbcCalidad(jdbc);
  }

  @Bean
  public UnidadDeTrabajo unidadDeTrabajo(PlatformTransactionManager transacciones) {
    return new JdbcUnidadDeTrabajo(new TransactionTemplate(transacciones));
  }

  /** {@code GET /ready} comprueba que la base responde. */
  @Bean
  public ComprobacionSalud saludBaseDeDatos(JdbcTemplate jdbc) {
    return new ComprobacionSalud() {
      @Override
      public String nombre() {
        return "base-de-datos";
      }

      @Override
      public boolean responde() {
        return Integer.valueOf(1).equals(jdbc.queryForObject("SELECT 1", Integer.class));
      }
    };
  }
}
