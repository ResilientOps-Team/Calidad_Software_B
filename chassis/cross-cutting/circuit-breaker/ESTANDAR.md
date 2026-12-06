# Estándar de tolerancia a fallos

Las llamadas de un servicio a otro aplican estas tres reglas.

## Reglas

| Mecanismo | Regla |
|-----------|-------|
| Timeout | Máximo 2 segundos |
| Reintentos | 3, con backoff, solo en los casos de "Qué se reintenta" |
| Circuit breaker | Se abre tras 5 fallos |

## Qué se reintenta

- Solo errores de conexión, timeouts, `502`, `503` y `504`.
- Solo en operaciones idempotentes (RFC 9110 §9.2.2).
- No se reintentan los `4xx` ni el `500`.
- Si la respuesta trae `Retry-After`, se respeta.

El contrato de `motor-coincidencias` declara idempotentes sus tres operaciones de `/api/v1`. Con
lotes grandes, tras un timeout conviene reintentar a lo sumo una vez.

## Comportamiento esperado

Si el servicio llamado no responde, el servicio que llama no devuelve un error 500:

- Si el motor cae, la importación del padrón se marca "pendiente" (PAD-15).
- Si el padrón cae, la campaña de notificaciones queda "en espera" (NOT-07).

## Dónde se aplica

En los clientes entre servicios, por ejemplo el cliente del motor en el padrón (PAD-15) y el
cliente del padrón en notificaciones (NOT-07).

## Requisitos relacionados

RNF-FIA-02: llamadas entre servicios con circuit breaker, que abre tras 5 fallos.