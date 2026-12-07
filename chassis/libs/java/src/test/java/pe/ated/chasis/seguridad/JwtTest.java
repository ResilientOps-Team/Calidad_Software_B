package pe.ated.chasis.seguridad;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class JwtTest {

  private static final Map<String, Object> CABECERA = Map.of("alg", "HS256", "typ", "JWT");

  private final Jwt jwt = new Jwt(new ObjectMapper(), TokenPrueba.SECRETO, TokenPrueba.EMISOR);

  private void rechaza(String token, String motivo) {
    assertThatThrownBy(() -> jwt.verificar(token, Instant.now()))
        .isInstanceOf(Jwt.TokenInvalido.class)
        .hasMessageContaining(motivo);
  }

  @Test
  void aceptaUnTokenValido() throws Exception {
    Identidad identidad = jwt.verificar(TokenPrueba.valido("rosa", "operador"), Instant.now());

    assertThat(identidad).isEqualTo(new Identidad("rosa", Rol.OPERADOR));
  }

  @Test
  void aceptaLosTresRoles() throws Exception {
    for (Rol rol : Rol.values()) {
      assertThat(jwt.verificar(TokenPrueba.valido("u", rol.valor()), Instant.now()).rol()).isEqualTo(rol);
    }
  }

  @Test
  void rechazaUnTokenVencido() {
    String token = TokenPrueba.firmar(TokenPrueba.SECRETO, CABECERA, TokenPrueba.carga("u", "operador", -10));

    rechaza(token, "expiró");
  }

  @Test
  void rechazaUnTokenSinExpiracionEntera() {
    Map<String, Object> carga = TokenPrueba.carga("u", "operador", 100);
    carga.put("exp", "mañana");

    rechaza(TokenPrueba.firmar(TokenPrueba.SECRETO, CABECERA, carga), "expiró");
  }

  @Test
  void rechazaUnaFirmaConOtroSecreto() {
    String token = TokenPrueba.firmar("otro-secreto", CABECERA, TokenPrueba.carga("u", "operador", 100));

    rechaza(token, "Firma inválida");
  }

  @Test
  void rechazaAlgNone() {
    String token =
        TokenPrueba.firmar(
            TokenPrueba.SECRETO, Map.of("alg", "none", "typ", "JWT"), TokenPrueba.carga("u", "operador", 100));

    rechaza(token, "Algoritmo no permitido");
  }

  @Test
  void rechazaOtroAlgoritmoDeFirma() {
    String token =
        TokenPrueba.firmar(
            TokenPrueba.SECRETO, Map.of("alg", "HS512"), TokenPrueba.carga("u", "operador", 100));

    rechaza(token, "Algoritmo no permitido");
  }

  @Test
  void rechazaOtroEmisor() {
    Map<String, Object> carga = TokenPrueba.carga("u", "operador", 100);
    carga.put("iss", "otro");

    rechaza(TokenPrueba.firmar(TokenPrueba.SECRETO, CABECERA, carga), "Emisor no permitido");
  }

  @Test
  void rechazaUnRolDesconocido() {
    rechaza(
        TokenPrueba.firmar(TokenPrueba.SECRETO, CABECERA, TokenPrueba.carga("u", "superusuario", 100)),
        "Rol no permitido");
  }

  @Test
  void rechazaUnTokenSinUsuario() {
    Map<String, Object> carga = new LinkedHashMap<>(TokenPrueba.carga(" ", "operador", 100));

    rechaza(TokenPrueba.firmar(TokenPrueba.SECRETO, CABECERA, carga), "no identifica al usuario");
  }

  @ParameterizedTest
  @ValueSource(strings = {"", "abc", "a.b", "a.b.c.d", "!!!.!!!.!!!"})
  void rechazaLoQueNoTieneFormatoDeJwt(String token) {
    assertThatThrownBy(() -> jwt.verificar(token, Instant.now())).isInstanceOf(Jwt.TokenInvalido.class);
  }

  @Test
  void rechazaUnaCabeceraQueNoEsUnObjetoJson() {
    String cabecera = TokenPrueba.codificar("[]".getBytes());
    String carga = TokenPrueba.codificar("{}".getBytes());

    rechaza(cabecera + "." + carga + ".firma", "formato");
  }

  @Test
  void rechazaUnaCabeceraQueNoEsJson() {
    String basura = TokenPrueba.codificar("no-es-json".getBytes());

    rechaza(basura + "." + basura + "." + basura, "formato");
  }
}
