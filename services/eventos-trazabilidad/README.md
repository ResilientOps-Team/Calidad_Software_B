# eventos-trazabilidad

Recibe un evento mínimo (`tipo`, `medicamento`, `profesional_id`, `especialidad`, `lat`, `lon`,
`timestamp`) y deriva datos útiles: ubigeo, región, turno, semana epidemiológica, etc.

## Estructura

```
src/
├── domain/           # Entidades, reglas y puertos
├── application/      # Casos de uso
├── infrastructure/   # Configuración, repositorios (memoria / CockroachDB) y migraciones
├── api/              # FastAPI
└── main.py
tests/
├── unit/
├── api/
├── contrato/
└── integracion/      # CockroachDB y RabbitMQ reales con Testcontainers (EVT-09, EVT-10)
```

## Uso

```bash
python -m venv .venv
pip install -e ".[dev]"
pytest
behave          # escenarios BDD en features/
uvicorn main:app --app-dir src --port 8083
```

## Persistencia en CockroachDB (EVT-09)

`ATED_REPOSITORIO` elige dónde se guardan los eventos:

| Valor | Uso |
|-------|-----|
| `memoria` (por defecto) | Pruebas unitarias, Behave y desarrollo sin base |
| `cockroach` | Despliegue (`deploy/docker-compose.yml`) |

La URL sale de `ATED_DATABASE_URL` (se acepta `postgresql://...`) o, si no está, de `ATED_DB_HOST`,
`ATED_DB_PORT`, `ATED_DB_NAME` y `ATED_DB_USER`.

- **Esquema:** tabla `eventos` con una columna por cada dato de entrada y cada dato derivado, e
  índices por región, provincia y distrito + fecha local para los indicadores. El código lo
  describe en [`tablas.py`](src/infrastructure/tablas.py) y lo crean las migraciones de Alembic
  en [`migraciones/versions/`](src/infrastructure/migraciones/versions/).
- **Migraciones:** la imagen ejecuta `python -m infrastructure.migrar` antes de uvicorn: aplica
  `alembic upgrade head` (no hace nada si ya está al día) y reintenta mientras la base no
  responde. Para crear una migración nueva, desde esta carpeta:
  `alembic revision -m "agrega columna x"`.
- **Reintentos:** las escrituras usan `run_transaction` de sqlalchemy-cockroachdb, que reintenta
  los abortos por contención (error 40001).
- **Zona horaria:** `TIMESTAMPTZ` guarda el instante, no la zona; el desfase original se guarda en
  `timestamp_desfase_min` para devolver el evento tal como llegó.
- **`/ready`** responde 503 (RFC 9457) si la base no contesta; `/health` sigue en 200.

## Publicación de `evento.registrado` (EVT-10)

Cada evento registrado se publica en RabbitMQ **después** de guardarse (ADR 0004).
`ATED_PUBLICADOR` elige `memoria` (por defecto, pruebas y Behave) o `rabbitmq` (despliegue,
con `ATED_RABBITMQ_URL`).

| Elemento | Valor |
|----------|-------|
| Exchange | `eventos` (topic, durable) |
| Routing key | `evento.registrado` |
| Cola | `evento.registrado` (durable, enlazada al exchange) |
| Cabecera `traceparent` | `00-<trace_id de la petición>-<tramo nuevo>-01` (W3C, estándar de trazas) |
| Propiedades | persistente, `application/json`, `message_id` = id del evento, `type` = `evento.registrado`, `app_id`, `timestamp` |
| Cuerpo | El mismo recurso que `GET /api/v1/eventos/{id}` (esquema `EventoRespuesta`; `tests/contrato` lo comprueba) |

Otros servicios pueden enlazar sus propias colas al exchange `eventos` con `evento.*` o
`evento.registrado`. Para verlo a mano: consola de RabbitMQ (<http://localhost:15672>) → *Queues*
→ `evento.registrado` → *Get messages*.

- **Confirmaciones del editor** y `mandatory`: `publicar` vuelve cuando el broker guardó el mensaje;
  si la conexión cayó, se reconecta una vez y se reintenta.
- **Si el broker falla**, el evento ya está guardado (la base es la fuente de verdad): la petición
  responde 201, el error queda en el log `eventos.publicacion` con `evento_id` y `trace_id`, y
  `/ready` responde 503 hasta que el broker vuelva. Ese evento no se republica: garantizar la
  entrega exigiría una bandeja de salida (*outbox*).
- Usa `pika.BlockingConnection` como `notificaciones` (con un cerrojo, porque no es seguro entre
  hilos). pika 1.5 la marca obsoleta para pika 2.0; el proyecto fija `pika<2`.

### Pruebas de integración

```bash
pytest -m integracion --no-cov        # levanta CockroachDB v24.2.5 y RabbitMQ 3.13 con Testcontainers
pytest -m "not integracion"           # solo las rápidas, sin Docker
```

Sin Docker, en local se omiten; en CI (`CI=true`) fallan, así nunca pasan en verde sin
ejecutarse. Con `ATED_DB_TEST_URL` / `ATED_RABBITMQ_TEST_URL` usan una base o un broker ya
levantados en lugar de los contenedores.
Comprueban el viaje de ida y vuelta de cada campo, la concurrencia, que lo guardado sobrevive a un
reinicio, que las migraciones suben, bajan y son idempotentes, y que el esquema migrado coincide
con `tablas.py` (si se cambia la tabla sin migración, la prueba falla). Para RabbitMQ: que el
mensaje llegue a la cola con el `trace_id` de la petición (el criterio de EVT-10), sus propiedades,
la topología durable, publicaciones concurrentes y la reconexión cuando el broker corta la
conexión.

## Datos derivados (EVT-04 / EVT-06)

| Dato | Regla | Código |
|------|-------|--------|
| `ubigeo` | Centroide de distrito más cercano (haversine). Fuera del Perú → `null` | `domain/geolocalizacion.py` |
| `distrito`, `provincia`, `region` | Código INEI `DDPPdd` resuelto en el catálogo | `domain/ubigeo.py` |
| `macro_region` | Norte / centro / sur según el departamento (nodos de la BD) | `domain/ubigeo.py` |
| `fecha_local`, `hora_local` | Timestamp convertido a hora de Perú (UTC-5, sin horario de verano) | `domain/calendario.py` |
| `dia_semana`, `es_fin_de_semana` | Día en español; sábado y domingo son fin de semana | `domain/calendario.py` |
| `turno` | Mañana 07–13, tarde 13–19, noche 19–07 | `domain/calendario.py` |
| `es_feriado` | Feriados nacionales fijos + Jueves y Viernes Santo (Pascua calculada) | `domain/calendario.py` |
| `semana_epidemiologica`, `anio_epidemiologico` | Semanas domingo–sábado; la semana 1 contiene el 4 de enero (MINSA/CDC) | `domain/calendario.py` |
| `mes`, `trimestre` | De la fecha local | `domain/calendario.py` |

> **Limitación conocida:** el catálogo de `infrastructure/catalogo_inei.py` es una semilla con
> las 25 capitales departamentales y algunos distritos; un evento se asigna a la capital más
> cercana. Con el catálogo completo de DAT-02 (y sus límites distritales) mejora la precisión
> sin cambiar el dominio, que depende del puerto `Geolocalizador`.

## Endpoints

| Método | Ruta |
|--------|------|
| GET | `/health` |
| GET | `/ready` |
| POST | `/api/v1/eventos` |
| GET | `/api/v1/eventos/{id}` |
| GET | `/api/v1/indicadores?nivel=region\|provincia\|distrito&desde=AAAA-MM-DD` |

## Contrato (EVT-03)

El contrato v1 está en [`api/openapi.yaml`](api/openapi.yaml) (OpenAPI 3.1): esquemas de
entrada y respuesta, los 22 datos derivados, errores RFC 9457, cabecera `traceparent` y
seguridad `bearerAuth` en `/api/v1/*`. Los consumidores (G5, tablero) lo revisan en el PR.

`tests/contrato/test_openapi.py` falla si el contrato y el código divergen: valida el YAML,
compara las operaciones con las de la app, comprueba los enums contra el dominio y valida
las respuestas reales (éxito y errores) contra los esquemas del contrato.

## Calidad (EVT-01)

Requisitos completos, con su forma de medición y la tarea que los verifica:
[g4-eventos-notificaciones.md](../../docs/criterios-calidad-costos/requisitos-servicios/g4-eventos-notificaciones.md).

| ID | Requisito | Umbral | Se verifica con |
|----|-----------|--------|-----------------|
| RNF-EVT-01 | Cobertura de pruebas | ≥ 70 % | `pytest` (`--cov-fail-under=70`) |
| RNF-EVT-02 | Latencia de `/api/v1/*` | p95 ≤ 300 ms | `pytest -m rendimiento` (humo); Locust (EVT-17) |
| RNF-EVT-03 | Datos derivados por evento | ≥ 20 | `tests/api/test_api.py` |
| RNF-EVT-04 | `trace_id` en respuestas, logs y mensajes | 100 % | `tests/api`, `tests/integracion/test_api_rabbitmq.py`; EVT-05 |
| RNF-EVT-05 | Errores RFC 9457 con `trace_id` | 100 % de 4xx/5xx | `tests/api`, `tests/contrato` |
| RNF-EVT-06 | `GET /health` | 200 en < 200 ms | `tests/api`, `HEALTHCHECK` |
| RNF-EVT-07 | Dominio: mutation score / tipado | ≥ 60 % / `mypy --strict` | mutmut (EVT-15), `mypy` |
| RNF-EVT-08 | Contrato = implementación | 0 diferencias | `tests/contrato` |

```bash
pytest -m rendimiento --no-cov   # humo de latencia (en proceso, sin red)
pytest tests/contrato            # contrato OpenAPI
```
