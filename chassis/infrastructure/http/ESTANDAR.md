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

## Implementación

Cada librería del chasis (`chassis/libs/<stack>`) implementa este formato para su stack.

## Verificación

La prueba de conformidad (`chassis/tests/`, PLT-11) comprueba el formato RFC 9457 de los
errores contra una URL.