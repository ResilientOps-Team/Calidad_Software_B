package pe.ated.padron.infra;

import static au.com.dius.pact.consumer.dsl.LambdaDsl.newJsonBody;
import static org.assertj.core.api.Assertions.assertThat;

import au.com.dius.pact.consumer.MockServer;
import au.com.dius.pact.consumer.dsl.LambdaDslObject;
import au.com.dius.pact.consumer.dsl.PactDslWithProvider;
import au.com.dius.pact.consumer.junit5.PactConsumerTestExt;

import au.com.dius.pact.consumer.junit5.PactTestFor;
import au.com.dius.pact.core.model.PactSpecVersion;
import au.com.dius.pact.core.model.V4Pact;
import au.com.dius.pact.core.model.annotations.Pact;
import au.com.dius.pact.core.model.annotations.PactDirectory;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.Duration;
import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.AfterAllCallback;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.api.extension.ExtensionContext;
import pe.ated.padron.domain.MotorCoincidencias.ParSimilar;
import pe.ated.padron.domain.MotorCoincidencias.RegistroComparable;

/**
 * Contrato del padrón como <b>consumidor</b> de {@code motor-coincidencias} (PAD-14).
 *
 * <p>Esta prueba usa {@link MotorHttp}, el cliente de verdad, contra un servidor de mentira que
 * Pact levanta, y de lo que ocurre escribe {@code services/motor-coincidencias/pacts/
 * padron-ciudadano.json}. Ese archivo lo verifica el motor en su propio CI. No se edita a mano:
 * se regenera al correr esta prueba. Solo recoge lo que el padrón usa de la respuesta (los
 * {@code pares}); lo demás del contrato lo describe el {@code openapi.yaml} del motor.
 */
// Primero RenombrarPact: los "después de todo" corren en orden inverso, así que el de Pact (que
// escribe el archivo) va antes que el nuestro (que lo renombra).
@ExtendWith({MotorPactTest.RenombrarPact.class, PactConsumerTestExt.class})
@PactTestFor(providerName = "motor-coincidencias", pactVersion = PactSpecVersion.V4)
@PactDirectory("../motor-coincidencias/pacts")
class MotorPactTest {

  private static final double UMBRAL = 0.92;

  private static final RegistroComparable JOSE_MINSA =
      new RegistroComparable("MINSA-000123", "José", "Núñez", "Quispe", LocalDate.of(1985, 3, 14));
  private static final RegistroComparable JOSE_MINAGRI =
      new RegistroComparable(
          "MINAGRI-004571", "JOSE", "NUNEZ", "QUISPE", LocalDate.of(1985, 3, 14));
  private static final RegistroComparable ANA =
      new RegistroComparable("MINSA-000789", "Ana", "Torres", "Vega", LocalDate.of(1975, 1, 30));
  private static final RegistroComparable LUIS_SIN_FECHA =
      new RegistroComparable("PRODUCE-001122", "Luis", "Mendoza", null, null);

  /**
   * Pact JVM nombra el archivo {@code <consumidor>-<proveedor>.json}; la convención del repositorio
   * (chassis/build-logic/ci/pacts.md) es {@code <consumidor>.json}. Solo se cambia el nombre: el
   * contenido queda tal como Pact lo escribió.
   */
  static final class RenombrarPact implements AfterAllCallback {
    @Override
    public void afterAll(ExtensionContext contexto) throws IOException {
      Path carpeta = Path.of("../motor-coincidencias/pacts");
      Path escrito = carpeta.resolve("padron-ciudadano-motor-coincidencias.json");
      if (Files.exists(escrito)) {
        Files.move(
            escrito, carpeta.resolve("padron-ciudadano.json"), StandardCopyOption.REPLACE_EXISTING);
      }
    }
  }

  /** Como lo serializa MotorHttp: los campos que faltan se omiten. */
  private static void registro(LambdaDslObject objeto, RegistroComparable r) {
    objeto.stringValue("id", r.id());
    objeto.stringValue("nombres", r.nombres());
    objeto.stringValue("apellido_paterno", r.apellidoPaterno());
    if (r.apellidoMaterno() != null) {
      objeto.stringValue("apellido_materno", r.apellidoMaterno());
    }
    if (r.fechaNacimiento() != null) {
      objeto.stringValue("fecha_nacimiento", r.fechaNacimiento().toString());
    }
  }

  @Pact(consumer = "padron-ciudadano")
  V4Pact dosRegistrosDeLaMismaPersona(PactDslWithProvider pacto) {
    return pacto
        .uponReceiving("dos registros de la misma persona escritos distinto")
        .method("POST")
        .path("/api/v1/agrupar")
        .headers(Map.of("Content-Type", "application/json"))
        .body(
            newJsonBody(
                    o -> {
                      o.array(
                          "registros",
                          a -> {
                            a.object(r -> registro(r, JOSE_MINSA));
                            a.object(r -> registro(r, JOSE_MINAGRI));
                          });
                      o.numberValue("umbral", UMBRAL);
                    })
                .build())
        .willRespondWith()
        .status(200)
        .headers(Map.of("Content-Type", "application/json"))
        .body(
            newJsonBody(
                    o ->
                        o.minArrayLike(
                            "pares",
                            1,
                            p -> {
                              p.stringType("a", "MINAGRI-004571");
                              p.stringType("b", "MINSA-000123");
                              p.decimalType("score", 0.9644);
                            }))
                .build())
        .toPact(V4Pact.class);
  }

  @Pact(consumer = "padron-ciudadano")
  V4Pact personasDistintasYUnRegistroIncompleto(PactDslWithProvider pacto) {
    return pacto
        .uponReceiving("registros distintos, uno sin apellido materno ni fecha")
        .method("POST")
        .path("/api/v1/agrupar")
        .headers(Map.of("Content-Type", "application/json"))
        .body(
            newJsonBody(
                    o -> {
                      o.array(
                          "registros",
                          a -> {
                            a.object(r -> registro(r, ANA));
                            a.object(r -> registro(r, LUIS_SIN_FECHA));
                          });
                      o.numberValue("umbral", UMBRAL);
                    })
                .build())
        .willRespondWith()
        .status(200)
        .headers(Map.of("Content-Type", "application/json"))
        .body(newJsonBody(o -> o.array("pares", a -> {})).build())
        .toPact(V4Pact.class);
  }

  @Test
  @PactTestFor(pactMethod = "dosRegistrosDeLaMismaPersona")
  void elPadronEntiendeUnParDelMotor(MockServer servidor) {
    MotorHttp motor = new MotorHttp(servidor.getUrl(), Duration.ofSeconds(2));

    List<ParSimilar> pares = motor.agrupar(List.of(JOSE_MINSA, JOSE_MINAGRI), UMBRAL);

    assertThat(pares).hasSize(1);
    assertThat(pares.get(0).a()).isEqualTo("MINAGRI-004571");
    assertThat(pares.get(0).b()).isEqualTo("MINSA-000123");
    assertThat(pares.get(0).score()).isBetween(0.0, 1.0);
  }

  @Test
  @PactTestFor(pactMethod = "personasDistintasYUnRegistroIncompleto")
  void sinParesElPadronNoFusionaNada(MockServer servidor) {
    MotorHttp motor = new MotorHttp(servidor.getUrl(), Duration.ofSeconds(2));

    assertThat(motor.agrupar(List.of(ANA, LUIS_SIN_FECHA), UMBRAL)).isEmpty();
  }
}
