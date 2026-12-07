# syntax=docker/dockerfile:1
# Imagen del motor de coincidencias (MOT-11): se compila en Debian 13 y corre
# en distroless cc-debian13 (glibc y libstdc++, sin shell ni gestor de
# paquetes, usuario nonroot). Menos de 50 MB.
#
# El contexto es la raiz del repo, porque el motor compila chassis/libs/cpp:
#   docker build -f services/motor-coincidencias/Dockerfile -t motor-coincidencias .
# Dockerfile.dockerignore, al lado de este archivo, deja entrar solo lo que se
# compila.
#
# Las bases van fijadas por digest; Dependabot las actualiza.

# Debian 13 y no otra version: su GCC 14 es el del libstdc++ de la imagen
# final. Con un GCC mas nuevo, el binario pediria simbolos GLIBCXX_ que alli
# no existen.
FROM debian:13-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS build
RUN apt-get update \
 && apt-get install -y --no-install-recommends g++ cmake make ca-certificates \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY chassis/libs/cpp chassis/libs/cpp
COPY services/motor-coincidencias services/motor-coincidencias
RUN cmake -S services/motor-coincidencias -B /build \
      -DCMAKE_BUILD_TYPE=Release -DMOTOR_PRUEBAS=OFF \
 && cmake --build /build --target motor -j"$(nproc)" \
 && strip /build/motor

FROM gcr.io/distroless/cc-debian13:nonroot@sha256:46bae1955087b0be4992274c775bbc94896c664fad4a45c0ab0cbbb6d4cf47ea
COPY --from=build /build/motor /app/motor
ENV ATED_PORT=8082
EXPOSE 8082
# 65532 es el usuario nonroot de distroless (existe en su /etc/passwd).
USER 65532:65532
# Sin shell ni curl: el propio binario pregunta a /health (motor --salud lee
# el mismo ATED_PORT y espera como maximo 2 s, menos que --timeout).
HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD ["/app/motor", "--salud"]
ENTRYPOINT ["/app/motor"]
