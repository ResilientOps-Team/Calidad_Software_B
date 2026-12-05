package pe.ated.ejemplo;

/** Código mínimo para comprobar el workflow reutilizable de Java. */
public final class Saludo {

    private Saludo() {
    }

    public static String para(String nombre) {
        if (nombre == null || nombre.isBlank()) {
            return "Hola";
        }
        return "Hola, " + nombre.strip();
    }
}
