# ADR 0005: W3C `traceparent` y logs JSON como estándar de observabilidad

- Estado: Propuesta
- Fecha: 2026-12-06

## Contexto
Una petición atraviesa servicios escritos en distintos lenguajes y se necesita trazabilidad de
punta a punta (RNF-MAN-03).

## Decisión
Usar la cabecera W3C `traceparent`, generada si no llega y propagada en llamadas y mensajes.
Cada evento se registra como una línea JSON en `stdout` con `timestamp`, `level`, `service`,
`version`, `node`, `trace_id` y `message`.

## Consecuencias
- Los logs de todos los servicios se buscan por `trace_id` (PLT-27).
- Cada librería del chasis debe implementar el formato.
- La prueba de conformidad verifica la traza y, con `--logs`, el formato.