package pe.ated.chasis.prueba;

import java.util.concurrent.atomic.AtomicBoolean;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import pe.ated.chasis.ChasisConfiguracion;
import pe.ated.chasis.salud.ComprobacionSalud;

/** Un servicio mínimo que usa el chasis, para probarlo de punta a punta. */
@SpringBootApplication
@Import(ChasisConfiguracion.class)
public class AplicacionPrueba {

  /** Interruptor de la dependencia de prueba que comprueba {@code /ready}. */
  public static final AtomicBoolean BASE_DE_DATOS_ARRIBA = new AtomicBoolean(true);

  @Bean
  ComprobacionSalud baseDeDatos() {
    return new ComprobacionSalud() {
      @Override
      public String nombre() {
        return "base-de-datos";
      }

      @Override
      public boolean responde() {
        return BASE_DE_DATOS_ARRIBA.get();
      }
    };
  }

  @Bean
  ComprobacionSalud queFallaConUnaExcepcion() {
    return new ComprobacionSalud() {
      @Override
      public String nombre() {
        return "broker";
      }

      @Override
      public boolean responde() {
        if (!BASE_DE_DATOS_ARRIBA.get()) {
          throw new IllegalStateException("el broker explotó");
        }
        return true;
      }
    };
  }
}
