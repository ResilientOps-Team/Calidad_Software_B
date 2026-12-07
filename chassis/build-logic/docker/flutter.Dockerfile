# syntax=docker/dockerfile:1
# Imagen base del chasis para apps Flutter web (PLT-20).
# Copia este archivo a services/<app>/Dockerfile y ajusta PORT y SERVICE.
# Compila con `flutter build web` y sirve el resultado con nginx sin privilegios.
# /health responde el JSON del estándar del chasis desde nginx.

# --- Etapa 1: compila la app web ---------------------------------------------------------
FROM ghcr.io/cirruslabs/flutter:3.24.5 AS build
WORKDIR /build
COPY pubspec.* ./
RUN flutter pub get
COPY . .
RUN flutter build web --release

# --- Etapa 2: nginx sin root ---------------------------------------------------------------
FROM nginxinc/nginx-unprivileged:stable-alpine
ARG PORT=8080
ARG SERVICE=app
ARG VERSION=0.0.0
ENV ATED_PORT=${PORT}
USER root
RUN apk upgrade --no-cache
RUN cat > /etc/nginx/conf.d/default.conf <<'EOF'
server {
    listen __PORT__;
    root /usr/share/nginx/html;

    location = /health {
        default_type application/json;
        return 200 '{"status":"UP","service":"__SERVICE__","version":"__VERSION__","node":"web"}';
    }

    location / {
        try_files $uri $uri/ /index.html;
    }
}
EOF
RUN sed -i -e "s/__PORT__/${PORT}/" -e "s/__SERVICE__/${SERVICE}/" -e "s/__VERSION__/${VERSION}/" \
      /etc/nginx/conf.d/default.conf
COPY --from=build /build/build/web /usr/share/nginx/html
USER 101
EXPOSE ${PORT}
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null "http://127.0.0.1:${ATED_PORT}/health" || exit 1
