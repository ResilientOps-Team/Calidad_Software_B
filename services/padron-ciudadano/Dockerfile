# syntax=docker/dockerfile:1
# Padrón ciudadano. El contexto de build es la RAÍZ del repositorio, porque el servicio compila
# junto con él chassis/libs/java y empaqueta el catálogo de ubigeos de data/ubigeo:
#
#   docker build -f services/padron-ciudadano/Dockerfile -t ated/padron-ciudadano:dev .

FROM maven:3.9.9-eclipse-temurin-21 AS build
WORKDIR /repo
# Primero solo el pom: las dependencias se descargan una vez y quedan en caché mientras no cambie.
COPY services/padron-ciudadano/pom.xml services/padron-ciudadano/pom.xml
COPY chassis/libs/java/src chassis/libs/java/src
COPY data/ubigeo data/ubigeo
RUN mvn -B -q -f services/padron-ciudadano/pom.xml dependency:go-offline
COPY services/padron-ciudadano/src services/padron-ciudadano/src
# Las pruebas (y sus *IT con Docker) corren en el CI, no al construir la imagen.
RUN mvn -B -q -f services/padron-ciudadano/pom.xml package -DskipTests -Djacoco.skip=true

FROM eclipse-temurin:21-jre
ENV ATED_PORT=8081
RUN useradd --create-home --uid 10001 ated
WORKDIR /app
COPY --from=build /repo/services/padron-ciudadano/target/padron-ciudadano-*.jar app.jar
USER ated
EXPOSE 8081
HEALTHCHECK --interval=15s --timeout=3s --start-period=40s --retries=3 \
  CMD bash -c 'exec 3<>/dev/tcp/127.0.0.1/${ATED_PORT} && printf "GET /health HTTP/1.0\r\n\r\n" >&3 && head -n1 <&3 | grep -q " 200 "'
ENTRYPOINT ["java", "-XX:MaxRAMPercentage=75", "-jar", "app.jar"]
