# Prueba de carga Gatling sobre el padrón (PAD-22)

[`ConsultaPadronSimulation`](src/gatling/java/pe/ated/padron/carga/ConsultaPadronSimulation.java)
lanza **50 usuarios** (rampa de 20 s) contra el padrón real:

- `GET /api/v1/ciudadanos?dni=` (acepta 200 o 404)
- `GET /api/v1/productores`

Umbrales (RNF-PAD-04): **p95 ≤ 300 ms** y errores ≤ 1 %. Si no se cumplen, Gatling sale con
código distinto de 0.

## Ejecutar

Con el padrón en marcha (CockroachDB + servicio; ver el [README del servicio](../README.md)):

```bash
cd services/padron-ciudadano/carga
mvn -B gatling:test
```

El reporte HTML queda en `reportes/`. En Windows PowerShell las mismas variables funcionan con
`$env:ATED_PADRON_URL=...`.

## Parámetros

| Variable | Por defecto | Para qué |
|----------|-------------|----------|
| `ATED_PADRON_URL` | `http://localhost:8081` | URL del padrón |
| `ATED_JWT_SECRET` | `secreto-solo-para-pruebas` | Mismo secreto HS256 que el servicio |
| `ATED_PADRON_DNI` | `42388604` | DNI a consultar (404 cuenta como éxito) |
