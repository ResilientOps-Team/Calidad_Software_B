# syntax=docker/dockerfile:1
# Imagen base del chasis para servicios Java 21 / Spring Boot con Maven (PLT-20).
# Copia este archivo a services/<servicio>/Dockerfile y ajusta PORT.
# Espera: pom.xml que genere un jar ejecutable con `mvn package` (por ejemplo con
# spring-boot-maven-plugin). El servicio debe escuchar en ATED_PORT
# (en Spring Boot: server.port=${ATED_PORT:8081}).

# --- Etapa 1: compila el jar con Maven ---------------------------------------------------
FROM maven:3.9.9-eclipse-temurin-21 AS build
WORKDIR /build
COPY pom.xml ./
RUN mvn -q -B dependency:go-offline
COPY src ./src
RUN mvn -q -B -DskipTests package \
 && jar="$(ls target/*.jar | grep -vE '(-sources|-javadoc|-tests)\.jar$' | head -n 1)" \
 && test -n "$jar" \
 && cp "$jar" /build/app.jar

# --- Etapa 2: solo el JRE y el jar ---------------------------------------------------------
FROM eclipse-temurin:21-jre-alpine
ARG PORT=8080
ENV ATED_PORT=${PORT} \
    JAVA_OPTS="-XX:MaxRAMPercentage=75"
RUN apk upgrade --no-cache \
 && addgroup -S -g 10001 ated && adduser -S -D -u 10001 -G ated ated
WORKDIR /app
COPY --from=build /build/app.jar app.jar
USER 10001
EXPOSE ${PORT}
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=3 \
  CMD wget -q -O /dev/null "http://127.0.0.1:${ATED_PORT}/health" || exit 1
ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar /app/app.jar"]
