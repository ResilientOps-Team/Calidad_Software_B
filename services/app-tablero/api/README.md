# Contratos que consume la app

La app no expone APIs propias. Consume tres servicios a través del gateway, en el mismo origen
que la app (`http://localhost:8080`), así que no necesita CORS.

La fuente de verdad son los `openapi.yaml` de cada servicio; aquí no se copian, para que no queden
desactualizados. La revisión como consumidor está en [revision-contratos.md](revision-contratos.md).

| Servicio | Contrato | Grupo |
|----------|----------|-------|
| Padrón ciudadano | [services/padron-ciudadano/api/openapi.yaml](../../padron-ciudadano/api/openapi.yaml) | G2 |
| Eventos con trazabilidad | [services/eventos-trazabilidad/api/openapi.yaml](../../eventos-trazabilidad/api/openapi.yaml) | G4 |
| Notificaciones | [services/notificaciones/api/openapi.yaml](../../notificaciones/api/openapi.yaml) | G4 |

## Endpoints por pantalla

| Pantalla | CU | Método y ruta | Respuesta |
|----------|----|---------------|-----------|
| Inicio de sesión | — | `POST /auth/token` con `{"usuario", "rol"}` (emisor de desarrollo del gateway; roles `operador`, `funcionario`, `autoridad`) | `access_token` (JWT) |
| Padrón | CU-02 | `GET /api/v1/ciudadanos?dni={dni}` | `Ciudadano` |
| Calidad de datos | CU-03 | `GET /api/v1/calidad-datos` | `ReporteCalidadDatos` |
| Indicadores | CU-05 | `GET /api/v1/indicadores?nivel={region\|provincia\|distrito}&desde={AAAA-MM-DD}` | `IndicadoresRespuesta` |
| Campañas | CU-06 | `POST /api/v1/campanas` | `CampanaRespuesta` (201) |
| Campañas (avance) | CU-06 | `GET /api/v1/campanas/{campana_id}` | `CampanaRespuesta` |
| Estado de la plataforma | CU-07 | `GET /plataforma/objetivos` y `GET /plataforma/slos`: consultas fijas a Prometheus en el nginx de la app (ver [README](../README.md#estado-de-la-plataforma-app-09)) | Vector de `/api/v1/query` de Prometheus |
| Panel de SLOs | CU-07 | `GET /plataforma/objetivos` y `GET /plataforma/slos/detalle`: consultas fijas a Prometheus en el nginx de la app (ver [README](../README.md#panel-de-slos-app-19)) | Vector de `/api/v1/query` de Prometheus |

## Reglas para el cliente

- Toda petición a `/api/v1/*` lleva `Authorization: Bearer <JWT>`; sin token el gateway responde 401.
- Toda petición lleva `traceparent` (W3C, versión `00`).
- Los errores llegan como `application/problem+json` (RFC 9457) con `trace_id`; la app muestra
  `title` y `detail` y permite copiar el `trace_id`.
- Se ignoran los campos que el modelo no conozca, para tolerar versiones nuevas compatibles.

## Pruebas de contrato (APP-10)

[`test/contratos/`](../test/contratos/) verifica en la CI que lo que la app envía y espera cumple
los `openapi.yaml` de los proveedores:

- Cada interacción usa un repositorio real de la app (`lib/src/api/`) con un cliente HTTP que graba
  la petición y devuelve la respuesta esperada. La prueba valida la petición (ruta, parámetros de
  ruta y de consulta, cuerpo) y la respuesta (código, tipo de contenido y esquema) contra el
  contrato, y comprueba que la app la lee.
- Cubre todas las operaciones de la tabla de arriba que pasan por `/api/v1/*`, más los 404 de
  padrón y de campañas. `POST /auth/token` no entra: es el emisor de desarrollo del gateway y no
  tiene contrato.
- `validador_openapi.dart` aplica las palabras clave de JSON Schema que usan los tres contratos; una
  que no conozca (`allOf`, `anyOf`, ...) es un error, para que la prueba no pase en silencio.
  Acepta el `nullable: true` de notificaciones mientras siga abierta la observación C-08.
- Un cambio en cualquiera de los tres `openapi.yaml` también corre la CI de la app, así que un
  cambio incompatible se ve en el PR del proveedor.

Se valida contra OpenAPI y no con Pact por dos razones: `pact_dart` (0.8.0, la última versión)
exige `http` 0.13 y la app usa `http` 1.x a través de `ated_chasis`, así que no pueden convivir; y
un pact solo queda verificado si el proveedor lo verifica en su CI, cosa que hoy no hace ningún
servicio. La guía [`pacts.md`](../../../chassis/build-logic/ci/pacts.md) prevé esta alternativa.
