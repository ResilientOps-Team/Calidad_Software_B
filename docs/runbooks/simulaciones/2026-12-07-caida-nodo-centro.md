# Simulación · caída de `nodo-centro` y de un worker (2026-12-07)

Primer ensayo del [runbook](../caida-nodo-bd.md) con `deploy/scripts/simular-incidente.sh`, en
una laptop con Windows 11 y Docker Desktop. El sistema corrió con los perfiles `eventos` y
`notificaciones` a 20 peticiones/s. El padrón y el tablero todavía no tienen imagen.

Se hicieron tres corridas. Las dos primeras encontraron problemas, y la tercera se corrió con la
corrección de la plataforma.

## Resultado final (corrida 3)

| | Criterio | Resultado |
|:-:|----------|-----------|
| ✅ | 0 respuestas 5xx con un nodo caído (SLO 3) | 0 de 2 793 peticiones en el gateway |
| ✅ | p95 ≤ 300 ms y errores < 1 % (SLO 1 y 2) | `registrar-evento`: p95 89 ms, 0 % de errores |
| ✅ | Campaña completa con el nodo y una réplica caídos | 100/100 mensajes en 2 s con 1 worker |
| ✅ | Detección | `NodoBDCaido` a los 86 s de la caída |
| ✅ | Recuperación | `nodo-centro` sano a los 7 s de encenderlo; 3 réplicas completas a los 25 s |
| ❌ | Campaña en la línea base | 500 en `notificaciones` por una conexión vieja (hallazgo 3) |

Línea de tiempo:

| Tiempo | Evento |
|--------|--------|
| 00:02 | Carga k6 a 20 peticiones/s durante 270 s (`ping`, `registrar-evento`) |
| 01:05 | Línea base: `eventos-trazabilidad` con p95 98 ms, 601 respuestas 201 y 0 errores |
| 01:05 | **Incidente:** `docker stop nodo-centro` y `docker kill ated-notificaciones-worker-1` |
| 01:39 | `nodo-centro` apagado tras ceder sus leases (34 s) |
| 01:41 | Campaña de 100 mensajes completa con 1 worker y 2 nodos |
| 02:09 | Con el nodo caído: p95 96 ms, 599 respuestas 201 y 0 errores |
| 02:31 | Alerta `NodoBDCaido` disparada |
| 03:09 | **Recuperación:** `docker start nodo-centro ated-notificaciones-worker-1` |
| 03:16 | `nodo-centro` sano; HAProxy vuelve a enviarle tráfico |
| 03:34 | 3 nodos en Prometheus y 0 rangos sub-replicados |
| 03:35 | Recuperado: p95 95 ms y 0 errores |
| 04:51 | Total: 0 respuestas 5xx de 2 793 peticiones |

## Hallazgos

### 1. Errores 500 mientras el nodo se apagaba (plataforma, G1) · corregido

En la corrida 2, `eventos-trazabilidad` devolvió 6 respuestas 500 con
`server is not accepting clients, try another node`. Al empezar a apagarse, CockroachDB rechazaba
conexiones nuevas de inmediato. HAProxy tarda hasta 6 s (3 chequeos cada 2 s) en sacar al nodo,
y en ese intervalo seguía enviándole conexiones.

**Corrección:** `deploy/database/init/04-apagado-ordenado.sql`. El nodo se anuncia "no listo"
8 s antes de rechazar conexiones (`server.shutdown.initial_wait`) y espera hasta 15 s a que los
clientes cierren las suyas (`server.shutdown.connections.timeout`). En la corrida 3: 0 errores.
El apagado tarda más (34 s en lugar de 6 s), pero sigue dentro del `stop_grace_period` de 60 s.

### 2. `GET /api/v1/indicadores` no escala (G4, `eventos-trazabilidad`)

En las corridas 1 y 2, con `indicadores` en la carga, la línea base ya incumplía el SLO de
latencia **con los 3 nodos arriba**: p95 de 1,5 s a 3,7 s. Como `/health` también se atrasaba,
el health check del gateway (3 s) sacó al servicio y Traefik devolvió 354 respuestas 503.

Causa: `CalcularIndicadores` llama a `repositorio.listar()`, que lee **todos** los eventos, y
agrega en Python. Cada evento registrado hace más lenta la consulta: con 3 202 eventos ya satura
el único proceso de uvicorn. La agregación debería hacerse en SQL (`GROUP BY`) o sobre una tabla
de indicadores precalculados. Mientras se corrige, la simulación usa `ping` y `registrar-evento`
por defecto.

### 3. Conexiones viejas en el pool de `notificaciones` (G4)

En la corrida 3, la campaña de la línea base devolvió 500 con
`psycopg.errors.AdminShutdown: server is shutting down`. El pool conservaba una conexión a
`nodo-centro` de la corrida anterior, y `RepositorioCampanasCockroach._transaccion` solo
reintenta `SerializationFailure`.

Corrección sugerida: crear el `ConnectionPool` con `check=ConnectionPool.check_connection` y
reintentar también `AdminShutdown` y `OperationalError`. `eventos-trazabilidad` no tiene este
problema porque usa `pool_pre_ping=True`.

### 4. Otros

- **La alerta tarda 60-90 s** en dispararse: 15 s de scrape, más 15 s de evaluación, más el
  `for: 30s` de `NodoBDCaido`. Es aceptable para el SLO; la caída se ve antes en HAProxy
  (`localhost:8404`).
- **`Errores5xxConNodoCaido` puede seguir activa** hasta 5 minutos después de los 5xx que la
  dispararon (`increase(...[5m])`). En la corrida 3 se disparó por los 5xx de la corrida 2.
- **El worker de notificaciones todavía simula el SMTP** en memoria (`SmtpEnMemoria`): la
  campaña termina, pero no llega ningún correo a Mailpit.
- **Windows:** Hyper-V reservó el puerto 26257 (rango 26232-26331) y `docker compose up` falló.
  Ahora el puerto local se cambia con `ATED_SQL_PORT` en `deploy/.env`.
