# Revisión de contratos como consumidor · G5 · app-tablero

Tarea **APP-03** ([#109]). El tablero consume tres APIs a través del gateway. Esta es la revisión
de sus contratos `openapi.yaml` desde el punto de vista del consumidor: si alcanzan para las
pantallas del tablero y qué conviene corregir antes de generar los modelos de APP-06 ([#112]).

**Fecha de revisión:** 2026-12-07 · **Versión de los contratos en `main`:** `1.0.0` (OpenAPI 3.1.0).

## Veredicto

| Contrato | Grupo | PR | Veredicto |
|----------|-------|----|-----------|
| [`padron-ciudadano`](../../padron-ciudadano/api/openapi.yaml) | G2 | [#244] | ✅ **Aprobado** con observaciones menores |
| [`eventos-trazabilidad`](../../eventos-trazabilidad/api/openapi.yaml) | G4 | [#11] | ✅ **Aprobado** con observaciones |
| [`notificaciones`](../../notificaciones/api/openapi.yaml) | G4 | [#129] | ✅ **Aprobado** con 2 correcciones pedidas |

Los tres contratos cubren las pantallas CU-02, CU-03, CU-05 y CU-06. Ninguna observación bloquea
APP-06: mientras se corrigen, la app aplica las medidas de la columna "Mientras tanto".

## Cobertura de las pantallas

| Pantalla | CU | Endpoint | ¿Alcanza? |
|----------|----|----------|-----------|
| Padrón: búsqueda por DNI y linaje | CU-02 | `GET /api/v1/ciudadanos?dni=` → `Ciudadano` | ✅ El linaje viene en `fuentes[]` (fuente, código de origen, fecha y datos crudos) |
| Calidad de datos | CU-03 | `GET /api/v1/calidad-datos` → `ReporteCalidadDatos` | ✅ Duplicados, inconsistencias, completitud total, por campo y por fuente (ver C-01) |
| Indicadores por región, provincia y distrito | CU-05 | `GET /api/v1/indicadores?nivel=&desde=` → `IndicadoresRespuesta` | ✅ Con filtrado en la app (ver C-05) |
| Campañas y avance en vivo | CU-06 | `POST /api/v1/campanas` y `GET /api/v1/campanas/{campana_id}` → `CampanaRespuesta` | ✅ Con consulta periódica (ver C-10 y C-11) |
| Estado de la plataforma | CU-07 | — | ⏳ No depende de estos contratos: necesita una ruta a Prometheus en el gateway (APP-09) |

## Observaciones

Severidad: **Importante** = conviene corregirlo antes de APP-08 · **Menor** = mejora la
experiencia o la consistencia · **Info** = sin cambio pedido.

| ID | Contrato | Severidad | Observación | Pedido | Mientras tanto (app) | Issue |
|----|----------|-----------|-------------|--------|----------------------|-------|
| C-01 | padrón | Menor | `inconsistencias.por_tipo` y `completitud_por_campo` son mapas abiertos: el contrato no dice qué claves trae cada uno. | Documentar las claves posibles (por ejemplo, `enum` o lista en `description`). | Mostrar las claves tal como llegan, ordenadas por cantidad. | #ISSUE-PADRON |
| C-02 | padrón / eventos / notificaciones | Menor | El patrón de `traceparent` es distinto: padrón acepta `^[0-9a-f]{2}-…` y G4 exige `^00-…`. | Usar un solo patrón en los tres (el del estándar del chasis). | El cliente siempre envía versión `00`. | #ISSUE-TRANSVERSAL |
| C-03 | padrón | Info | `GET /api/v1/ciudadanos?dni=` devuelve un solo `Ciudadano` (no una lista) y 404 si no existe. | — | Un 404 se muestra como "Sin resultados", no como error. | — |
| C-04 | padrón | Info | `GET /productores` (sin `/api/v1`) es interno para notificaciones y el gateway no lo publica. | — | La app no lo usa. | — |
| C-05 | eventos | Importante | `GET /api/v1/indicadores` no filtra por nivel superior: para bajar de región a provincia y a distrito hay que traer todo el nivel. | Agregar `padre` (prefijo de ubigeo, por ejemplo `padre=13`). | Filtrar en la app por el prefijo de `codigo` (ubigeo de 2, 4 o 6 dígitos). | #ISSUE-EVENTOS |
| C-06 | eventos | Menor | Sin `hasta` ni paginación; a nivel distrito son unos 1 870 ubigeos. | Agregar `hasta` y paginación (`pagina`, `tamano`, como en padrón). | Pedir solo `region` y `provincia` por defecto. | #ISSUE-EVENTOS |
| C-07 | eventos | Info | `por_tipo` y `por_turno` usan las claves de `TipoEvento` y `Turno`, que están documentadas. | — | — | — |
| C-08 | notificaciones | Importante | `nullable: true` no es válido en OpenAPI 3.1 (`ProblemDetails.trace_id` y `CampanaRespuesta.trace_id`): los generadores lo tratan como no nulo. | Usar `type: [string, "null"]`, como padrón y eventos. | Modelar `trace_id` como `String?`. | #ISSUE-NOTIFICACIONES |
| C-09 | notificaciones | Importante | `POST` y `GET /api/v1/campanas` siguen declarando `501 NoImplementado` ("En NOT-01 responde 501"), pero NOT-03 y NOT-05 ya están cerrados. | Quitar el 501 y actualizar las descripciones. | Un 501 se muestra como "Función no disponible". | #ISSUE-NOTIFICACIONES |
| C-10 | notificaciones | Menor | No hay `GET /api/v1/campanas` (listado): si el usuario sale de la pantalla, pierde el `campana_id`. | Agregar el listado paginado, ordenado por fecha. | Guardar en memoria las campañas creadas en la sesión. | #ISSUE-NOTIFICACIONES |
| C-11 | notificaciones | Menor | `EstadoCampana` no explica sus valores: no dice cuáles son finales ni qué significan `borrador` y `en_espera`. | Documentar cada estado e indicar los finales. | Dejar de consultar en `completada` y `fallida`. | #ISSUE-NOTIFICACIONES |
| C-12 | los tres | Importante | Hay tres versiones de Problem Details (RFC 9457): padrón `Problema` (`detail` opcional, `errors` con `pointer` y `detail`), eventos `Problema` (`detail` obligatorio) y notificaciones `ProblemDetails` (`errors` sin tipo). | Un solo esquema compartido. Propuesta: el de padrón, que es el más completo. | El cliente de APP-05 lee `type`, `title`, `status`, `detail?`, `trace_id?` y `errors?`, e ignora los miembros desconocidos. | #ISSUE-TRANSVERSAL |
| C-13 | los tres | Info | Todos exigen `bearerAuth` (JWT), lo que coincide con el gateway; los roles por endpoint no están documentados. | — | La app oculta las pantallas por rol; la autorización la hace el backend. | — |

## Cómo usará la app estos contratos

- **APP-05:** el cliente HTTP envía `Authorization: Bearer <JWT>` y `traceparent`, y lee los
  errores `application/problem+json` con el esquema común de C-12.
- **APP-06:** los modelos y mocks se generan desde estos tres archivos; se ignoran los campos
  desconocidos y los nulables se modelan con `?`.
- **APP-10:** la validación de respuestas contra OpenAPI (o Pact) usa estos mismos archivos.

Cuando los grupos proveedores cierren los issues, esta revisión se actualiza en el mismo archivo.

[#11]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/11
[#109]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/109
[#112]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/112
[#129]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/129
[#244]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/244
