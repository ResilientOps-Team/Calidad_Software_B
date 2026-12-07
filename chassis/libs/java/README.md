# Librería del chasis en Java (`chasis-java`)

Implementa los estándares de [`chassis/cross-cutting/`](../../cross-cutting/) para los servicios
Java / Spring Boot (hoy, `padron-ciudadano`). Es la tarea **PAD-05** de G2.

| Estándar | Qué hace la librería | Clase |
|----------|----------------------|-------|
| [Salud](../../cross-cutting/health-check/ESTANDAR.md) | `GET /health` (vivo) y `GET /ready` (200, o 503 si una dependencia falla o tarda más de 2 s) | `SaludControlador`, `ComprobacionSalud` |
| [Métricas](../../cross-cutting/metrics/ESTANDAR.md) | `GET /metrics` con `http_requests_total` y el histograma `http_request_duration_seconds` (etiquetas `service`, `route`, `status`; límites 0,3 s y 2 s) | `MetricasControlador`, `MetricasHttp` |
| [Logs](../../cross-cutting/logging/ESTANDAR.md) | Una línea JSON por evento a stdout con los 7 campos, desde el primer log del arranque | `JsonLayout`, `logback.xml` |
| [Trazabilidad](../../cross-cutting/tracing/ESTANDAR.md) | Respeta `traceparent`; si falta o es inválido genera uno nuevo; el `trace_id` queda en el MDC de los logs | `Traza`, `PeticionFiltro` |
| [Errores](../../infrastructure/http/ESTANDAR.md) | Todo error sale como `application/problem+json` (RFC 9457) con `trace_id`; una ruta inexistente es 404 | `ManejadorErrores`, `ProblemaException` |
| [Seguridad](../../cross-cutting/security/ESTANDAR.md) | Valida el JWT HS256 de `emisor-tokens` en `/api/**` (401 sin token válido) y ofrece el rol de la petición | `JwtFiltro`, `Jwt`, `Seguridad` |

## Cómo usarla en un servicio

1. Dependencias del servicio (el `pom.xml` de `padron-ciudadano` es un ejemplo completo):
   `spring-boot-starter-web` y `micrometer-registry-prometheus`.
2. Compilar las fuentes de la librería junto con el servicio. `padron-ciudadano` las agrega como
   carpeta de fuentes con `build-helper-maven-plugin`
   (`../../chassis/libs/java/src/main/java` y `.../src/main/resources`), porque el Docker Compose
   y el CI compilan cada servicio desde su carpeta. También se puede instalar con
   `mvn install` en esta carpeta y declararla como dependencia `pe.ated:chasis-java`.
3. Activar el chasis en la clase principal:

   ```java
   @SpringBootApplication
   @Import(ChasisConfiguracion.class)
   public class Aplicacion { ... }
   ```

4. Propiedades de `application.properties` que el chasis necesita:

   ```properties
   server.port=${ATED_PORT:8081}
   spring.main.banner-mode=off
   spring.mvc.problemdetails.enabled=true
   spring.web.resources.add-mappings=false
   ```

   El banner se desactiva porque se imprime fuera de Logback y rompería la regla de "una línea
   JSON por evento". Las otras dos hacen que los errores de Spring MVC y las rutas inexistentes
   salgan como Problem Details.

### Configuración (solo variables `ATED_*`)

| Variable | Para qué | Si falta |
|----------|----------|----------|
| `ATED_SERVICE_NAME` | `service` de logs, métricas y `/health` | `desconocido` |
| `ATED_SERVICE_VERSION` | `version`; si no está, se usa `META-INF/build-info.properties` | `desconocido` |
| `ATED_NODO` | `node` de logs y `/health` | `desconocido` |
| `ATED_JWT_SECRET` | Secreto HS256 de los JWT. **No tiene valor por defecto en el código** | toda petición a `/api/` responde 401 |
| `ATED_PORT` | Puerto (lo lee el servicio con `server.port`) | el del servicio |

### Dependencias de `/ready`

Cada dependencia es un bean `ComprobacionSalud`:

```java
@Bean
ComprobacionSalud baseDeDatos(DataSource datos) {
  return new ComprobacionSalud() {
    public String nombre() { return "base-de-datos"; }
    public boolean responde() { /* SELECT 1 */ }
  };
}
```

### Errores y roles

```java
throw new ProblemaException(404, "No existe un ciudadano con ese identificador.");
Seguridad.exigirRol(peticion, Rol.OPERADOR);   // 401 sin identidad, 403 con otro rol
```

Un error inesperado responde 500 con un mensaje genérico: el texto de la excepción puede traer
datos de la petición, así que no sale en la respuesta ni en el log (solo el tipo de la excepción).

## Decisiones

- **Sin Spring Boot Actuator.** El estándar fija los nombres de las métricas y las rutas
  (`/health`, `/ready`, `/metrics`), y Actuator usa otros. Se usa Micrometer con su registro de
  Prometheus directamente.
- **JWT sin librería externa.** El emisor es HS256 con tres claims (`iss`, `sub`, `rol`) y `exp`;
  verificarlo son 60 líneas con `javax.crypto`, comparación en tiempo constante y rechazo de
  `alg: none`. Menos dependencias que auditar (PAD-21).
- **Logs ASCII.** Los caracteres no ASCII salen como `\uXXXX`, igual que la librería de Python, para
  que ninguna consola o redirección falle por la codificación.
- **Log de acceso sin datos personales.** Se registra la plantilla de la ruta
  (`/api/v1/ciudadanos/{id}`), nunca la URL con el id ni la consulta (`?dni=`).
  `/health` y `/metrics` van a nivel DEBUG: Docker y Prometheus los consultan cada pocos segundos.

## Pruebas

```bash
mvn verify                  # 79 pruebas; JaCoCo exige >= 80 % de líneas (hoy 96 %)
sh tests/conformidad.sh     # levanta el servicio de ejemplo y corre chassis/tests (PLT-11)
```

`tests/conformidad.sh` arranca `pe.ated.chasis.prueba.ServidorEjemplo` (un servicio mínimo en
`src/test`) y le aplica la [prueba de conformidad](../../tests/README.md) con sus logs: 7 de 7
verificaciones. Lo ejecuta el workflow
[`ci-chasis-java.yml`](../../../.github/workflows/ci-chasis-java.yml).

## Estructura

```
src/main/java/pe/ated/chasis/
├── ChasisConfiguracion.java   # @Import: registra todo lo de abajo
├── config/                    # IdentidadServicio (nombre, versión, nodo)
├── traza/                     # Traza (W3C) y PeticionFiltro (traza + métricas + log de acceso)
├── log/                       # JsonLayout (Logback)
├── problema/                  # ProblemaException, ManejadorErrores, ProblemaHttp
├── salud/                     # SaludControlador, ComprobacionSalud
├── metricas/                  # MetricasControlador, MetricasHttp
└── seguridad/                 # Jwt, JwtFiltro, Seguridad, Rol, Identidad
src/main/resources/logback.xml # JSON a stdout desde el arranque
```
