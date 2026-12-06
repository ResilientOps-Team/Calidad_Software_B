# Estándar de trazabilidad

Cada petición lleva un identificador de traza que la acompaña por todos los servicios.
Se usa la cabecera `traceparent` del estándar W3C Trace Context.

## Reglas

- Si la petición trae `traceparent`, el servicio lo respeta y lo usa.
- Si no llega, el servicio genera uno nuevo.
- Si el `traceparent` que llega es inválido, se ignora y se genera uno nuevo; no se responde con
  error (W3C Trace Context).
- Se propaga en toda llamada saliente (HTTP a otro servicio).
- Se propaga en los mensajes que se publican al broker, para no perder la traza entre servicios
  (por ejemplo, `evento.registrado`, EVT-10).
- El `trace_id` va en cada línea de log (ver estándar de logs) y en las respuestas de error.
- No se exige devolver `traceparent` en las respuestas: el `trace_id` se devuelve en las
  respuestas de error.

## Formato

```text
traceparent: 00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01
```

| Parte | Ejemplo | Significado |
|-------|---------|-------------|
| versión | `00` | Versión del formato |
| `trace-id` | `4bf92f35...4736` | 32 caracteres hexadecimales en minúscula; es el `trace_id` de los logs |
| `parent-id` | `00f067aa0ba902b7` | 16 caracteres hexadecimales; identifica el tramo que llama |
| flags | `01` | Indicadores de la traza |

## Verificación

La prueba de conformidad (`chassis/tests/`, PLT-11) pide una ruta inexistente, con y sin
`traceparent`, y comprueba en el campo `trace_id` del error que el servicio genere un `trace-id`
(que no sea todo ceros) cuando no llega y que reutilice el que llega.