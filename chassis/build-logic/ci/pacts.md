# Contratos con Pact (PLT-17)

Un **pact** es un archivo JSON donde el servicio que **llama** (consumidor) registra qué
petición hace y qué respuesta espera de otro servicio (proveedor). El proveedor lo verifica en
su CI contra su API en ejecución: si un cambio rompe lo que el consumidor espera, el build falla
antes del merge.

Complementa al contrato OpenAPI de cada servicio (ADR 0006): OpenAPI describe todo lo que
ofrece el proveedor; el pact recoge solo lo que cada consumidor usa de verdad.

## Dónde van los pacts

Cada pact vive en la carpeta del **proveedor**, con el nombre del consumidor:

```text
services/<proveedor>/pacts/<consumidor>.json
```

- `<proveedor>` y `<consumidor>` son los nombres de carpeta de `services/`
  (`padron-ciudadano`, `motor-coincidencias`, `eventos-trazabilidad`, `notificaciones`,
  `app-tablero`).
- En el JSON, `consumer.name` y `provider.name` llevan esos mismos nombres.
- Lo escribe el consumidor: lo genera su prueba de contrato y se sube al repositorio tal como
  sale, sin editarlo a mano.
- Como está dentro de la carpeta del proveedor, el CI del proveedor corre cuando alguien cambia
  su servicio o su pact.

## Pacts del proyecto

| Consumidor | Proveedor | Archivo | Tareas |
|------------|-----------|---------|--------|
| `padron-ciudadano` (G2) | `motor-coincidencias` (G3) | `services/motor-coincidencias/pacts/padron-ciudadano.json` | PAD-14, MOT-09 |
| `notificaciones` (G4) | `padron-ciudadano` (G2) | `services/padron-ciudadano/pacts/notificaciones.json` | NOT-06, PAD-14 |
| `app-tablero` (G5) | los servicios detrás del gateway | `services/<proveedor>/pacts/app-tablero.json` | APP-10 |

Si Pact para Dart no es viable, `app-tablero` valida las respuestas contra el OpenAPI
(APP-10).

## Reglas

- Sin datos personales reales ni secretos en los ejemplos del pact.
- Un cambio de API actualiza `openapi.yaml` y deja sus pacts verificados (Definition of Done).
- Si un pact cambia, lo revisan el consumidor y el proveedor.

## Verificación en CI

El proveedor verifica sus pacts con el verificador standalone `pact-verifier`, que soporta
las especificaciones de Pact hasta la V4. No se usa el verificador antiguo en Ruby
(`pact-provider-verifier`), que no soporta V3 ni V4. El workflow reutilizable se documenta
en el siguiente paso de PLT-17.