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
(`pact-provider-verifier`), que no soporta V3 ni V4.

El workflow reutilizable
[`reutilizable-pact.yml`](../../../.github/workflows/reutilizable-pact.yml) hace esto:

1. Busca `*.json` en la carpeta de pacts del proveedor; si no hay ninguno, termina en verde.
2. Descarga `pact-verifier`.
3. Ejecuta `start-command`, que levanta el proveedor en segundo plano.
4. Espera a que `ready-path` responda `200`.
5. Verifica todos los pacts de la carpeta contra el proveedor. Si alguno falla, el job falla.

### Uso en el CI de un servicio

```yaml
  pacts:
    uses: ./.github/workflows/reutilizable-pact.yml
    with:
      provider-name: motor-coincidencias
      pacts-dir: services/motor-coincidencias/pacts
      start-command: <comando que deja el servicio escuchando en segundo plano>
      provider-port: 8082
```

### Parámetros

| Parámetro | Por defecto | Para qué |
|-----------|-------------|----------|
| `provider-name` | (obligatorio) | Nombre del proveedor, igual al de su carpeta en `services/` |
| `pacts-dir` | (obligatorio) | Carpeta con los pacts del proveedor |
| `start-command` | (obligatorio) | Comando que levanta el proveedor en segundo plano y termina de inmediato |
| `provider-port` | (obligatorio) | Puerto en el que escucha el proveedor |
| `working-directory` | `.` | Carpeta desde la que se ejecuta `start-command` |
| `ready-path` | `/health` | Ruta que responde `200` cuando el proveedor está listo |
| `ready-timeout` | `60` | Segundos máximos de espera a que el proveedor esté listo |
| `verifier-version` | `1.4.0` | Versión de `pact_verifier_cli` |


## Ejemplo

[`ejemplos/pact/`](ejemplos/pact/) tiene un proveedor mínimo (`proveedor.py`) y su pact
(`pacts/consumidor-ejemplo.json`). [`ci-plataforma.yml`](../../../.github/workflows/ci-plataforma.yml)
lo usa para comprobar dos cosas: que el proveedor conforme pasa la verificación y que, con
`PROVEEDOR_ROTO=1`, que renombra un campo de la respuesta, la verificación falla.