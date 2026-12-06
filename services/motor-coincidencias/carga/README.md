# Prueba de carga k6 sobre el motor (MOT-17)

[`motor.js`](motor.js) corre dos escenarios a la vez contra el motor real:

- `POST /api/v1/comparar` a ritmo constante (50 rps por defecto): SLO p95 ≤ 300 ms, errores < 1 %.
- `POST /api/v1/agrupar` con lotes de 10 000 registros en serie, un VU: p95 < 2 s
  (umbral de la sección Calidad del README del motor).

Un 503 con `Retry-After` en `/agrupar` es la respuesta de admisión del contrato (respuesta
`Sobrecarga`), no un error: el escenario espera ese tiempo y reintenta.

## Ejecutar

Con el motor compilado en Release y en marcha (ver la sección
[Prueba de carga HTTP](../README.md#prueba-de-carga-http-k6) del README del motor):

```bash
services/motor-coincidencias/carga/correr-k6.sh
```

Usa el `k6` local si está instalado; si no, el contenedor `grafana/k6` con la red del host.
En Docker Desktop (Windows/macOS) `--network host` no llega al `localhost` de la máquina:
ahí conviene el `k6` local, o `ATED_MOTOR_URL=http://host.docker.internal:8082`.
El reporte queda en `reportes/motor-k6.txt` (resumen) y `motor-k6.json` (completo), y el
script sale con código 99 si algún umbral no se cumple.

## Parámetros

| Variable | Por defecto | Para qué |
|----------|-------------|----------|
| `ATED_MOTOR_URL` | `http://localhost:8082` | URL del motor |
| `ATED_K6_RPS` | `50` | Peticiones por segundo de `/comparar` |
| `ATED_K6_DURACION` | `1m` | Duración de ambos escenarios |
| `ATED_K6_LOTE` | `10000` | Registros por lote de `/agrupar` |

El lote imita un padrón: nombres casi todos distintos (8000 combinaciones con acentos y Ñ) y
~5 % de duplicados con errata, mitad de los registros sin fecha de nacimiento.
