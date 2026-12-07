# Prueba de conformidad del chasis (PLT-11)

Comprueba, contra la URL de un servicio en ejecución, que cumple el "enchufe estándar" del
chasis, sin importar su stack. Devuelve **0** si es conforme y **1** si no lo es, así que sirve
como quality gate en CI (PLT-19) y como demo en la sustentación.

```bash
pip install -e chassis/tests
python -m conformidad http://localhost:8082
```

```text
Prueba de conformidad del chasis · http://localhost:8082
  [OK] health: 200 en 4 ms
  [OK] ready: 200: dependencias disponibles
  [OK] metricas: contador y histograma con service, route y status
  [OK] errores: 404 con Problem Details (RFC 9457) y trace_id
  [OK] traceparent (generado): genera un trace-id cuando no llega traceparent
  [OK] traceparent (reutilizado): respeta el trace-id que llega en traceparent
  [OMITIDO] logs: usa --logs ARCHIVO (o --logs - para leer de stdin)
Resultado: 6/6 verificaciones correctas → CONFORME
```

## Qué verifica

| Verificación | Regla | Estándar |
|--------------|-------|----------|
| `health` | `GET /health` → `200` en menos de 200 ms, JSON con `status: "UP"`, `service`, `version` y `node` no vacíos | [health-check](../cross-cutting/health-check/ESTANDAR.md) |
| `ready` | `GET /ready` → `200` (dependencias disponibles) o `503` (alguna caída) | [health-check](../cross-cutting/health-check/ESTANDAR.md) |
| `metricas` | `GET /metrics` en texto Prometheus con `http_requests_total` y el histograma `http_request_duration_seconds`, ambos con `service`, `route` y `status` | [metrics](../cross-cutting/metrics/ESTANDAR.md) |
| `errores` | Una ruta inexistente responde `404` con `Content-Type: application/problem+json` y los campos `type`, `title`, `status`, `detail` y `trace_id` | [http](../infrastructure/http/ESTANDAR.md) |
| `traceparent (generado)` | Sin `traceparent` de entrada, el servicio devuelve un `trace_id` W3C nuevo (32 hex, no todo ceros) | [tracing](../cross-cutting/tracing/ESTANDAR.md) |
| `traceparent (reutilizado)` | Con `traceparent` de entrada, devuelve el mismo `trace-id` | [tracing](../cross-cutting/tracing/ESTANDAR.md) |
| `logs` (opcional) | Cada línea es un objeto JSON con los 7 campos, `level` válido, `timestamp` ISO-8601 en UTC y `trace_id` W3C | [logging](../cross-cutting/logging/ESTANDAR.md) |

El `trace_id` devuelto se lee del cuerpo del error (campo `trace_id`) o, si no lo hay, de la
cabecera `traceparent` de la respuesta.

> **Supuesto:** los estándares no dicen qué responde un servicio ante una ruta que no existe.
> La prueba asume **404 con Problem Details**, que es como verifica el formato de errores y la
> propagación de la traza sin depender de las rutas propias de cada servicio.

## Logs

Los logs van a `stdout` del contenedor, así que no se leen por HTTP. Pásalos con `--logs`:

```bash
# Desde un archivo
python -m conformidad http://localhost:8082 --logs motor.log

# Directo desde Docker Compose
docker compose -f deploy/docker-compose.yml --profile motor logs --no-log-prefix motor-coincidencias \
  | python -m conformidad http://localhost:8082 --logs -
```

## Puertos de los servicios

| Servicio | URL local |
|----------|-----------|
| padron-ciudadano | http://localhost:8081 |
| motor-coincidencias | http://localhost:8082 |
| eventos-trazabilidad | http://localhost:8083 |
| notificaciones | http://localhost:8084 |

## Desarrollo

Escrita con TDD (el historial muestra cada ciclo `test` → `feat` → `refactor`). Solo usa la
biblioteca estándar de Python 3.12; las pruebas levantan dos servicios HTTP de prueba, uno
conforme y otro que no, en `tests/conftest.py`.

```bash
cd chassis/tests
pip install -e ".[dev]"
python -m ruff check .
python -m pytest --cov=src
```

La CI es el gate `Herramienta de conformidad` de
[`quality-gates.yml`](../../.github/workflows/quality-gates.yml): usa el workflow reutilizable de
Python y exige al menos 80 % de cobertura. El mismo workflow corre esta prueba contra la imagen de
cada servicio de
[`conformidad-servicios.json`](../build-logic/ci/conformidad-servicios.json) (ver
[Quality gates](../build-logic/ci/README.md#quality-gates)).
