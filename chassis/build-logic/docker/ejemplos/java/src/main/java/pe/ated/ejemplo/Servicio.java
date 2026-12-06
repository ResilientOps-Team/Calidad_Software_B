package pe.ated.ejemplo;

import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;

/** Servicio mínimo con GET /health según el estándar del chasis. */
public final class Servicio {

    private Servicio() {
    }

    public static void main(String[] args) throws IOException {
        int puerto = Integer.parseInt(System.getenv().getOrDefault("ATED_PORT", "8080"));
        String salud = "{\"status\":\"UP\",\"service\":\"ejemplo-java\",\"version\":\"0.1.0\","
                + "\"node\":\"" + System.getenv().getOrDefault("ATED_NODO", "local") + "\"}";

        HttpServer servidor = HttpServer.create(new InetSocketAddress(puerto), 0);
        servidor.createContext("/health", intercambio -> {
            byte[] cuerpo = salud.getBytes(StandardCharsets.UTF_8);
            intercambio.getResponseHeaders().set("Content-Type", "application/json");
            intercambio.sendResponseHeaders(200, cuerpo.length);
            try (OutputStream salida = intercambio.getResponseBody()) {
                salida.write(cuerpo);
            }
        });
        servidor.start();
        System.out.println("{\"level\":\"INFO\",\"message\":\"escuchando en " + puerto + "\"}");
    }
}
