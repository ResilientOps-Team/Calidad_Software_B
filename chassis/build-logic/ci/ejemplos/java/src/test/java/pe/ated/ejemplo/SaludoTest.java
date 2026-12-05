package pe.ated.ejemplo;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

class SaludoTest {

    @Test
    void saludaPorNombre() {
        assertEquals("Hola, Ana", Saludo.para("  Ana "));
    }

    @Test
    void sinNombreSaludaGenerico() {
        assertEquals("Hola", Saludo.para(" "));
        assertEquals("Hola", Saludo.para(null));
    }
}
