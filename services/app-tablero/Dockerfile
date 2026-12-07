# syntax=docker/dockerfile:1
# Imagen de app-tablero (APP-12): compila la app web con Flutter y la sirve con nginx sin root.
#
# Parte de la plantilla del chasis (chassis/build-logic/docker/flutter.Dockerfile, PLT-20) con un
# cambio: Flutter se instala desde el archivo oficial, fijado por versión y checksum, porque
# ghcr.io/cirruslabs/flutter dejó de publicarse en la 3.44 y la app necesita Flutter 3.50
# (very_good_analysis 11.1 pide Dart 3.14). Para actualizar Flutter, cambia FLUTTER_VERSION y
# FLUTTER_SHA256 con los valores de
# https://storage.googleapis.com/flutter_infra_release/releases/releases_linux.json

# --- Etapa 1: Flutter SDK -----------------------------------------------------------------
FROM debian:12.8-slim AS flutter
ARG FLUTTER_VERSION=3.50.2
ARG FLUTTER_SHA256=7a625ddf6a3370342e36e9a8b81092150f02455457ba81a17286e1ad0fd71462
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
# Herramientas de build en una etapa que no llega a la imagen final: fijar sus versiones de apt
# rompería el build con cada parche de Debian.
# hadolint ignore=DL3008
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl git unzip xz-utils \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /tmp/flutter.tar.xz \
      "https://storage.googleapis.com/flutter_infra_release/releases/stable/linux/flutter_linux_${FLUTTER_VERSION}-stable.tar.xz" \
 && echo "${FLUTTER_SHA256}  /tmp/flutter.tar.xz" | sha256sum -c - \
 && tar -xJf /tmp/flutter.tar.xz -C /opt --no-same-owner \
 && rm /tmp/flutter.tar.xz
ENV PATH="/opt/flutter/bin:${PATH}"
RUN git config --global --add safe.directory '*' \
 && flutter config --no-analytics --no-cli-animations \
 && flutter precache --web

# --- Etapa 2: build web -------------------------------------------------------------------
FROM flutter AS build
WORKDIR /build
COPY pubspec.yaml pubspec.lock ./
RUN flutter pub get --enforce-lockfile
COPY . .
RUN flutter build web --release \
 && sed -n 's/^version: *\([0-9][^ +]*\).*/\1/p' pubspec.yaml > VERSION \
 && test -s VERSION

# --- Etapa 3: nginx sin root --------------------------------------------------------------
FROM nginxinc/nginx-unprivileged:1.27-alpine
ARG PORT=8090
ARG SERVICE=app-tablero
ENV ATED_PORT=${PORT}
# root (uid 0) solo para preparar la configuración; la imagen corre como 101.
USER 0
COPY nginx/default.conf /etc/nginx/conf.d/default.conf
COPY --from=build /build/VERSION /tmp/VERSION
RUN sed -i -e "s/__PORT__/${PORT}/g" -e "s/__SERVICE__/${SERVICE}/g" \
      -e "s/__VERSION__/$(cat /tmp/VERSION)/g" /etc/nginx/conf.d/default.conf \
 && rm /tmp/VERSION
COPY --from=build /build/build/web /usr/share/nginx/html
USER 101
RUN nginx -t
EXPOSE ${PORT}
# Forma shell a propósito: necesita expandir ${ATED_PORT} (igual que la plantilla del chasis).
# hadolint ignore=DL3025
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null "http://127.0.0.1:${ATED_PORT}/health" || exit 1
