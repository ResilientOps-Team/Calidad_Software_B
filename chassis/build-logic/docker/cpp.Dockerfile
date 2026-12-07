# syntax=docker/dockerfile:1
# Imagen base del chasis para servicios C++20 con CMake (PLT-20).
# Copia este archivo a services/<servicio>/Dockerfile y ajusta PORT y BINARY
# (BINARY es el nombre del target ejecutable de CMake). El binario debe leer ATED_PORT.
#
# Build y runtime usan la misma versión de Debian para que la libstdc++ coincida.

# --- Etapa 1: compila el target en Release --------------------------------------------------
FROM debian:13-slim AS build
RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ cmake make ca-certificates \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /build
COPY . .
ARG BINARY=servicio
RUN cmake -S . -B out -DCMAKE_BUILD_TYPE=Release \
 && cmake --build out --target "${BINARY}" -j"$(nproc)" \
 && bin="$(find out -type f -name "${BINARY}" -perm -u+x | head -n 1)" \
 && test -n "$bin" \
 && cp "$bin" /build/servicio

# --- Etapa 2: solo el binario ------------------------------------------------------------------
FROM debian:13-slim
ARG PORT=8080
ENV ATED_PORT=${PORT}
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 10001 ated
COPY --from=build /build/servicio /app/servicio
USER 10001
EXPOSE ${PORT}
# La imagen slim no trae curl ni wget: se consulta /health con bash.
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
  CMD bash -c 'exec 3<>/dev/tcp/127.0.0.1/${ATED_PORT} && printf "GET /health HTTP/1.0\r\n\r\n" >&3 && head -n 1 <&3 | grep -q " 200 "'
CMD ["/app/servicio"]
