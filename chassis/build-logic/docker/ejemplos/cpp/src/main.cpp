// Servicio mínimo con GET /health según el estándar del chasis.
#include <arpa/inet.h>
#include <netinet/in.h>
#include <sys/socket.h>
#include <unistd.h>

#include <cstdlib>
#include <iostream>
#include <string>

int main() {
    const char* puerto_env = std::getenv("ATED_PORT");
    const int puerto = puerto_env != nullptr ? std::atoi(puerto_env) : 8080;

    const int servidor = socket(AF_INET, SOCK_STREAM, 0);
    const int si = 1;
    setsockopt(servidor, SOL_SOCKET, SO_REUSEADDR, &si, sizeof(si));

    sockaddr_in direccion{};
    direccion.sin_family = AF_INET;
    direccion.sin_addr.s_addr = htonl(INADDR_ANY);
    direccion.sin_port = htons(static_cast<uint16_t>(puerto));
    if (bind(servidor, reinterpret_cast<sockaddr*>(&direccion), sizeof(direccion)) != 0 ||
        listen(servidor, 16) != 0) {
        std::cerr << R"({"level":"ERROR","message":"no se pudo abrir el puerto"})" << '\n';
        return 1;
    }
    std::cout << R"({"level":"INFO","message":"escuchando"})" << std::endl;

    const std::string salud = R"({"status":"UP","service":"ejemplo-cpp","version":"0.1.0","node":"local"})";
    for (;;) {
        const int cliente = accept(servidor, nullptr, nullptr);
        if (cliente < 0) {
            continue;
        }
        char peticion[1024] = {};
        const ssize_t leidos = read(cliente, peticion, sizeof(peticion) - 1);
        const bool es_salud = leidos > 0 && std::string(peticion).rfind("GET /health ", 0) == 0;
        const std::string cuerpo = es_salud ? salud : R"({"title":"No encontrado","status":404})";
        const std::string respuesta = std::string(es_salud ? "HTTP/1.0 200 OK" : "HTTP/1.0 404 Not Found") +
            "\r\nContent-Type: application/json\r\nContent-Length: " + std::to_string(cuerpo.size()) +
            "\r\nConnection: close\r\n\r\n" + cuerpo;
        [[maybe_unused]] const ssize_t escritos = write(cliente, respuesta.data(), respuesta.size());
        close(cliente);
    }
}
