package pe.ated.padron;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.Import;
import pe.ated.chasis.ChasisConfiguracion;

/** Punto de entrada del padrón ciudadano. */
@SpringBootApplication
@Import(ChasisConfiguracion.class)
public class PadronApplication {

  public static void main(String[] args) {
    SpringApplication.run(PadronApplication.class, args);
  }
}
