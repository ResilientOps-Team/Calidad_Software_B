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
| Estado de la plataforma | CU-07 | Pendiente: ruta a Prometheus en el gateway (APP-09) | — |

## Reglas para el cliente

- Toda petición a `/api/v1/*` lleva `Authorization: Bearer <JWT>`; sin token el gateway responde 401.
- Toda petición lleva `traceparent` (W3C, versión `00`).
- Los errores llegan como `application/problem+json` (RFC 9457) con `trace_id`; la app muestra
  `title` y `detail` y permite copiar el `trace_id`.
- Se ignoran los campos que el modelo no conozca, para tolerar versiones nuevas compatibles.
