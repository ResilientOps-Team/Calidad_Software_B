# Estándar de tolerancia a fallos

Las llamadas de un servicio a otro aplican estas tres reglas.

## Reglas

| Mecanismo | Regla |
|-----------|-------|
| Timeout | Máximo 2 segundos |
| Reintentos | 3, con backoff |
| Circuit breaker | Se abre tras 5 fallos |

## Comportamiento esperado

Si el servicio llamado no responde, el servicio que llama no devuelve un error 500:

- Si el motor cae, la importación del padrón se marca "pendiente" (PAD-15).
- Si el padrón cae, la campaña de notificaciones queda "en espera" (NOT-07).

## Dónde se aplica

En los clientes entre servicios, por ejemplo el cliente del motor en el padrón (PAD-15) y el
cliente del padrón en notificaciones (NOT-07).