# Estándar de logs

Cada evento se escribe como una línea JSON en `stdout`. No se usan archivos de log ni otros
formatos, así cualquier servicio, sin importar su stack, se lee y se busca igual.

## Campos obligatorios

| Campo | Contenido |
|-------|-----------|
| `timestamp` | Fecha y hora en ISO-8601, UTC (`2026-12-04T21:15:30.123Z`) |
| `level` | `DEBUG`, `INFO`, `WARN` o `ERROR` |
| `service` | Nombre del servicio, igual al de su carpeta en `services/` |
| `version` | Versión del servicio |
| `node` | Nodo donde corre |
| `trace_id` | Identificador de traza, el de la cabecera `traceparent` |
| `message` | Descripción breve del evento |

## Ejemplo

```json
{"timestamp":"2026-12-04T21:15:30.123Z","level":"INFO","service":"padron-ciudadano","version":"0.1.0","node":"nodo-1","trace_id":"4bf92f3577b34da6a3ce929d0e0e4736","message":"ciudadano consultado"}
```

## Reglas

- Un evento por línea, sin saltos de línea dentro del JSON.
- Todos los logs de una misma petición comparten el mismo `trace_id`.
- Ni datos personales ni secretos en `message`.

## Verificación

La prueba de conformidad (PLT-11) comprueba que cada línea sea JSON válido y tenga los siete
campos. El validador de la kata TDD (PLT-12) aplica las mismas reglas.