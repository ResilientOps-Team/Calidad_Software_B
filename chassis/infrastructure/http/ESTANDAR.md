# Estándar de errores

Las respuestas de error de la API usan JSON *Problem Details*, según el
[RFC 9457](https://www.rfc-editor.org/rfc/rfc9457). Aplica a todos los servicios, sea cual
sea su stack.

## Campos

| Campo | Significado |
|-------|-------------|
| `type` | URI que identifica el tipo de problema (RFC 9457) |
| `title` | Resumen corto del tipo de problema (RFC 9457) |
| `status` | Código de estado HTTP (RFC 9457) |
| `detail` | Explicación de este caso concreto (RFC 9457) |
| `trace_id` | Identificador de traza de la petición |

## Ejemplo

```json
{
  "type": "about:blank",
  "title": "Not Found",
  "status": 404,
  "detail": "La ruta no existe.",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736"
}
```

## Reglas

- El `Content-Type` es `application/problem+json`.
- `status` es un número igual al código HTTP de la respuesta.
- Una ruta inexistente responde `404` en este formato.

## Implementación

Cada librería del chasis (`chassis/libs/<stack>`) implementa este formato para su stack.

## Verificación

La prueba de conformidad (`chassis/tests/`, PLT-11) pide una ruta inexistente y comprueba el
código `404`, el `Content-Type` y los cinco campos.