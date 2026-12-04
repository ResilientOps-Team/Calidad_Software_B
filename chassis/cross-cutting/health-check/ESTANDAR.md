# Estándar de salud (health check)

## Propósito
Permitir que cualquier herramienta (Docker, el gateway, Prometheus, la prueba de
conformidad) sepa si un servicio está vivo y listo para recibir tráfico.

## Reglas obligatorias
Todo servicio expone dos endpoints, sin autenticación:

### `GET /health` (liveness)
- Responde `200` en **menos de 200 ms**.
- No consulta dependencias externas.
- Cuerpo:

```json
{ "status": "UP", "service": "padron-ciudadano", "version": "0.1.0", "node": "nodo-1" }
```

| Campo | Descripción |
|-------|-------------|
| `status` | Siempre `"UP"` si el proceso está vivo |
| `service` | Nombre del servicio, igual al de la carpeta en `services/` |
| `version` | Versión semántica del servicio |
| `node` | Identificador del nodo donde corre |

### `GET /ready` (readiness)
- Comprueba las dependencias del servicio (base de datos, broker, etc.).
- `200` si todas responden; `503` si alguna falla.

## Cómo se verifica
La prueba de conformidad (`chassis/tests/`, tarea PLT-11) llama a `/health` y `/ready`
y falla si el código, los campos o el tiempo de respuesta no cumplen.

## Requisitos relacionados
Alineado con RNF-FIA-01 del módulo 1.