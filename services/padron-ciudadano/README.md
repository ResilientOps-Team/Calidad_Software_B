# Padrón Ciudadano

Servicio Java 21 · Spring Boot 3 · Maven que importa fuentes heterogéneas, consolida un
**ID único por persona**, guarda el linaje de cada dato y expone segmentaciones. Usa
`motor-coincidencias` para normalizar y agrupar registros.

- **Responsable:** G2 (`@ResilientOps-Team/g2-padron`)
- **Puerto:** 8081
- **Endpoints principales (`/api/v1`):** `POST /importaciones`, `GET /ciudadanos/{id}`,
  `GET /ciudadanos?dni=`, `GET /productores?cultivo=&region=`, `GET /calidad-datos`

Reemplaza a `service-a`. Ver la arquitectura en
[docs/proyecto/02-arquitectura-y-estandares.md](../../docs/proyecto/02-arquitectura-y-estandares.md).

## Compilar y probar

Requiere JDK 21+ y Maven 3.9 (compila con `--release 21`):

```bash
cd services/padron-ciudadano
mvn test          # pruebas unitarias: rápidas y sin Docker
mvn verify        # además las de integración (*IT) + cobertura JaCoCo (mínimo 70 % de líneas)
```

Las pruebas `*IT` levantan un CockroachDB real con Testcontainers (la misma versión que
`deploy/docker-compose.yml`), así que `mvn verify` necesita Docker. Con `-DskipITs` se omiten, pero
entonces la cobertura baja del umbral y `verify` falla: para iterar usa `mvn test`.

## Base de datos

El esquema (`src/main/resources/db/migration`) lo crea Flyway al arrancar. La conexión se configura
con variables de entorno:

| Variable | Por defecto | |
|---|---|---|
| `ATED_DB_HOST` / `ATED_DB_PORT` | `localhost` / `26257` | dentro de compose: `haproxy` / `26257` |
| `ATED_DB_NAME` | `padron` | |
| `ATED_DB_USER` | `padron` | el entorno de desarrollo no usa contraseña |
| `ATED_DB_PASSWORD` | vacía | |

Tablas: `importaciones` (cada CSV y su estado), `ciudadanos` (una fila por persona; el **DNI es
único**, así que dos importaciones simultáneas no pueden crear dos personas con el mismo DNI),
`registros_fuente` (el linaje: cada fila válida de cada CSV, con la fila original) y `productores`
(índice por cultivo y región, que es como los consulta notificaciones).

CockroachDB resuelve los choques entre transacciones abortando una (SQLSTATE `40001`); la
`UnidadDeTrabajo` repite esa transacción hasta 3 veces.

## Fuentes CSV

Cada ministerio exporta con su propio formato. `LectorFuentes` decodifica el archivo (UTF-8, con o
sin BOM; si no es UTF-8 válido, ISO-8859-1), elige el formato por las columnas de la primera línea
(o por el campo `fuente`) y devuelve filas limpias. Una fila inválida se anota con su número y no
detiene la lectura; un archivo vacío, mal formado o sin las columnas de la fuente sí la detiene.

| | MINSA | MINAGRI | PRODUCE |
|---|---|---|---|
| Separador | `,` | `;` | `\|` |
| Apellidos | `apellido_paterno`, `apellido_materno` | una columna `APELLIDOS` | `ape_paterno`, `ape_materno` |
| Fecha | `1985-03-14` | `14/03/1985` | `19850314` |
| Ubigeo | código `010101` | nombres de departamento, provincia y distrito | número sin el 0 inicial |
| Extra | | cultivo, hectáreas (`2,50`), celular, correo | tipo de documento |

Qué se limpia: el DNI al que se le cayeron los ceros iniciales se rellena; los apellidos juntos
("ROJAS DEL CASTILLO", "Soto Gomez" en el paterno) se separan respetando partículas (`DE LA`,
`DEL`, `SAN`); los espacios sobrantes se quitan; el ubigeo se valida contra el catálogo del INEI
(`data/ubigeo`). Cada arreglo queda anotado como una *inconsistencia* del registro, que luego usa
`GET /calidad-datos`. Una fila se rechaza si no tiene nombres ni apellido paterno, si el DNI no es
un DNI, si la fecha no existe o no es creíble, o si un nombre pasa de 100 caracteres (límite del
motor). Los mensajes de error nunca incluyen datos personales.

## Cuándo dos registros son la misma persona

Lo decide `PoliticaFusion` (dominio, sin HTTP ni base de datos):

1. **Mismo DNI → misma persona**, sin consultar al motor.
2. **Sin DNI → similitud del motor ≥ 0,92 y la misma fecha de nacimiento.** El motor compara solo
   los nombres; la fecha la comprueba el padrón.
3. Dos DNI distintos **nunca** se fusionan, aunque el motor los vea parecidos (hay homónimos).
4. Dos personas que ya estaban en el padrón no se fusionan entre sí.

Como la fecha debe coincidir, al motor solo se le envían grupos con la misma fecha de nacimiento, en
llamadas de a lo sumo 10 000 registros (su límite). El motor es un puerto (`MotorCoincidencias`):
las pruebas lo reemplazan con Mockito.

## API

El contrato es `api/openapi.yaml`. Todas las rutas de `/api/v1` exigen un JWT (HS256, el mismo
secreto que el emisor de tokens: `ATED_JWT_SECRET`); `/health`, `/ready` y `/metrics` no.

| Ruta | Rol | Respuesta |
|---|---|---|
| `POST /api/v1/importaciones` (multipart: `archivo`, `fuente` opcional) | `operador` | 201 consolidada · 202 pendiente · 422 archivo inválido |
| `GET /api/v1/importaciones/{id}` | cualquiera | estado y contadores |
| `GET /api/v1/ciudadanos/{id}` · `GET /api/v1/ciudadanos?dni=` | cualquiera | la persona con su linaje (`fuentes`) |
| `GET /api/v1/productores?cultivo=&region=&pagina=&tamano=` | cualquiera | productores **con correo**, paginados |
| `GET /productores?…` | sin token | lo mismo, para `notificaciones` dentro de la red de Docker Compose |
| `GET /api/v1/calidad-datos` | cualquiera | duplicados, inconsistencias y completitud |

El cultivo y la región se comparan sin distinguir mayúsculas ni tildes, y `region` admite varias
separadas por comas (`PUNO,CUSCO`).

## Si el motor no responde

Una importación primero **guarda** todos sus registros y recién después los consolida. El cliente del
motor (`MotorHttp`) tiene timeout de 2 s, un solo reintento con espera (solo ante un fallo de
conexión o un 502, 503 o 504) y un cortacircuitos (Resilience4j). Si aun así no responde, la
importación queda `pendiente` (HTTP 202, nunca 500) y una tarea la consolida cada 30 s
(`ated.reintento.cada`) cuando el motor vuelve. El motor solo se consulta si hay registros sin DNI que
comparar (con DNI, la identidad es el DNI): una importación donde todo trae DNI se consolida aunque
el motor esté caído.

Se consolida una importación a la vez por instancia. Entre instancias, lo que impide crear dos veces
a la misma persona con DNI es la restricción única de la base: la transacción que pierde se repite.

## Contratos (Pact)

Complementan al `openapi.yaml`: el OpenAPI describe todo lo que ofrece el servicio y un pact recoge
solo lo que un consumidor usa de verdad (convención en
[chassis/build-logic/ci/pacts.md](../../chassis/build-logic/ci/pacts.md)).

| Sentido | Pact | Quién lo verifica |
|---|---|---|
| El padrón **consume** `motor-coincidencias` | `../motor-coincidencias/pacts/padron-ciudadano.json` | `MotorPactTest` lo **genera** con `MotorHttp`; el motor lo verifica en su CI (MOT-09) |
| `notificaciones` **consume** el padrón | `pacts/notificaciones.json` | `PactNotificacionesIT` lo **verifica** contra el servicio real, con CockroachDB y los datos que cada interacción pide |

`MotorPactTest` reescribe el pact del motor cada vez que corre: no se edita a mano. Si un cambio de la
API rompe lo que notificaciones usa de `GET /productores`, `PactNotificacionesIT` falla antes del
merge.

## Estructura

```
padron-ciudadano/
├── pom.xml
├── src/main/java/pe/ated/padron/
│   ├── domain/        # Reglas de negocio, sin dependencias de HTTP ni de BD
│   ├── application/   # Casos de uso, y los puertos (interfaces) que necesitan del exterior
│   ├── infra/         # Implementaciones JDBC de los puertos de persistencia
│   └── api/           # Controladores REST y serialización
├── src/main/resources/
│   └── db/migration/  # Migraciones de Flyway
├── src/test/java/     # Pruebas unitarias, de arquitectura y de integración (*IT)
├── api/               # openapi.yaml (contrato)
└── config/            # Configuración externalizada
```

`ArquitecturaTest` falla si `domain` usa HTTP, Spring o JDBC, si `application` usa JDBC, o si una
capa depende de otra que no le corresponde (`api` → `application` → `domain`); `infra` no la usa
nadie salvo el arranque de Spring.

El servicio compila junto con él las fuentes de `chassis/libs/java` (logs JSON, `/health`, `/ready`,
`/metrics`, errores RFC 9457 y JWT), así que el contexto de build es la raíz del repositorio.

El código, el `pom.xml`, el `Dockerfile` y el `openapi.yaml` los agrega G2.

## Calidad

Requisitos de calidad del padrón (PAD-01). El detalle, con la forma de medirlos y la tarea que
los verifica, está en
[requisitos-servicios/g2-padron-ciudadano.md](../../docs/criterios-calidad-costos/requisitos-servicios/g2-padron-ciudadano.md).

| Requisito | Umbral | Cómo se mide |
|-----------|--------|--------------|
| Cobertura de pruebas del servicio | **≥ 70 %** (≥ 80 % en `chassis/libs/java`) | JaCoCo en `mvn verify` |
| Latencia de las APIs | **p95 ≤ 300 ms** con 50 usuarios concurrentes | [Gatling](carga/README.md) y el histograma `http_request_duration_seconds` |
| Duplicados con el mismo DNI | **0** | Regla de fusión del dominio, restricción única en la BD y `GET /api/v1/calidad-datos` |
| Motor de coincidencias caído | importación "pendiente", **0** respuestas 5xx | Timeout ≤ 2 s, un reintento y circuit breaker |
| Calidad del dominio | mutation score **≥ 60 %** | PIT sobre `domain` |
| Dependencias | **0** vulnerabilidades altas (CVSS ≥ 7) | OWASP Dependency-Check |
| Análisis estático | **0** errores bloqueantes | Checkstyle, PMD y SpotBugs |
