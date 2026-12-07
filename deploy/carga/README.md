# Prueba de carga k6 sobre el gateway (PLT-25)

[`gateway.js`](gateway.js) manda un ritmo constante de peticiones al gateway y las reparte entre
los endpoints elegidos. Al terminar reporta, **por endpoint**, el p95, el p99 y la tasa de
errores contra el SLO del módulo 7: **p95 < 300 ms** y **errores < 1 %**.

## Ejecutar

Con el sistema levantado (`cd deploy && docker compose up -d`), desde la raíz del repositorio:

```bash
deploy/carga/correr-k6.sh
```

k6 corre en un contenedor (`grafana/k6`) dentro de la red `ated`, así que no hay que instalarlo.
El reporte queda en `deploy/carga/reportes/k6-resumen.md` (tabla) y `k6-resumen.json`, y también
se imprime al final:

```
| Endpoint | Petición | p95 | p99 | Errores | p95 OK | Errores OK |
|----------|----------|----:|----:|--------:|:------:|:----------:|
| ping | `GET /ping` | 12.3 ms | 20.1 ms | 0.00 % | ✅ | ✅ |
| indicadores | `GET /api/v1/indicadores?nivel=region` | 180.4 ms | 260.0 ms | 0.20 % | ✅ | ✅ |
| registrar-evento | `POST /api/v1/eventos` | 340.2 ms | 410.0 ms | 0.00 % | ❌ | ✅ |
```

El script termina con código **99** si algún endpoint no cumple el SLO, así sirve como compuerta
en la CI.

## Parámetros

| Variable | Por defecto | Para qué |
|----------|-------------|----------|
| `ATED_K6_ENDPOINTS` | `ping,indicadores,registrar-evento` | Endpoints a probar, separados por coma |
| `ATED_K6_RPS` | `20` | Peticiones por segundo en total |
| `ATED_K6_DURACION` | `1m` | Duración (`30s`, `2m`, …) |
| `ATED_GATEWAY_URL` | `http://gateway:8080` | Gateway (nombre dentro de la red `ated`) |

```bash
ATED_K6_RPS=50 ATED_K6_DURACION=2m deploy/carga/correr-k6.sh
ATED_K6_ENDPOINTS=ping,indicadores,ciudadano,productores deploy/carga/correr-k6.sh
```

Endpoints disponibles: `ping`, `indicadores`, `registrar-evento` (eventos), `ciudadano`,
`productores`, `calidad-datos` e `importar` (padrón). `importar` sube un CSV de 4 filas del
MINAGRI a `POST /api/v1/importaciones` con una persona repetida y mal escrita, así que el padrón
llama al motor (`POST /api/v1/agrupar`): es la forma de poner al motor, que es interno, bajo
carga. Acepta `201` y también `202` (motor caído: la importación queda pendiente, según el
contrato).

## Cómo funciona

- En `setup()` pide un token de desarrollo en `POST /auth/token` (PLT-15). Si el gateway no
  emite tokens, envía las peticiones sin token.
- Cada petición lleva la etiqueta `endpoint` y un `traceparent` nuevo.
- Cada endpoint tiene su propio umbral (`http_req_duration{endpoint:...}` y
  `http_req_failed{endpoint:...}`). Así k6 calcula las métricas por separado y falla si alguno
  no cumple.
- Un código distinto de los esperados para cada endpoint cuenta como error (por ejemplo, 502 si
  el servicio no está levantado).

Mientras corre, en Grafana (http://localhost:3000, PLT-26) se ve la carga en el tablero de SLOs.
