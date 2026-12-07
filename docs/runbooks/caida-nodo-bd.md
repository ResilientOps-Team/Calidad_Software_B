# Runbook · Caída de un nodo de la base de datos (o de una réplica de servicio)

**Escenario:** "Terremoto en Lima". Se cae `nodo-centro` (o cualquier nodo de CockroachDB) y,
a la vez, una réplica de un servicio, por ejemplo un worker de notificaciones.
**Tarea:** PLT-28 (#39). **Dueño:** G1 · Plataforma y DevOps.
**Ensayo automatizado:** `deploy/scripts/simular-incidente.sh`. El último registro está en
[simulaciones/](simulaciones/).

## Qué esperar

CockroachDB guarda cada dato en los 3 nodos (factor de replicación 3) y necesita 2 de 3 para
leer y escribir. **Con un nodo caído el sistema sigue funcionando.** Con dos caídos se pierde
el quórum y las bases dejan de responder.

| Pieza | Qué pasa cuando cae `nodo-centro` |
|-------|-----------------------------------|
| CockroachDB | Los otros 2 nodos toman los *leases* del nodo caído en unos segundos |
| HAProxy (`haproxy:26257`) | Deja de enviarle conexiones tras 3 chequeos fallidos de `/health?ready=1` (≈ 6 s) |
| Servicios | Siguen respondiendo; una transacción puede necesitar un reintento (`40001`, `40003`) |
| Workers de notificaciones | Los que quedan vivos siguen leyendo la cola; la campaña termina más lento |
| Prometheus | Alerta `NodoBDCaido` (crítica) entre 60 y 90 s después de la caída |

## 1. Detectar

Cualquiera de estas señales:

- Alerta **`NodoBDCaido`** en Prometheus (http://localhost:9090/alerts): `<nodo> no responde`.
- Alerta **`Errores5xxConNodoCaido`**: hubo respuestas 5xx mientras un nodo estaba caído. Es más
  grave, porque significa que los usuarios ya lo notaron.
- Tablero **ATED · SLOs y burn rate** en Grafana (http://localhost:3000): el panel de nodos en
  rojo y, si hay impacto, el burn rate de disponibilidad o de latencia sube.
- Estado de HAProxy en http://localhost:8404: un servidor de `sql` en rojo (`DOWN`).

## 2. Diagnosticar (≈ 2 minutos)

```bash
cd deploy
docker compose ps nodo-norte nodo-centro nodo-sur haproxy   # ¿qué contenedor está caído?
docker logs --tail 50 nodo-centro                           # ¿por qué se detuvo?
docker exec nodo-norte cockroach sql --insecure --host=haproxy:26257 -e \
  "SELECT node_id, address, is_live, ranges FROM crdb_internal.gossip_nodes ORDER BY node_id;"
```

Decide la severidad:

| Situación | Severidad | Qué hacer |
|-----------|-----------|-----------|
| 1 nodo caído, 0 errores 5xx | **Aviso** | Restaurar con calma (paso 4) |
| 1 nodo caído y errores 5xx en algún servicio | **Crítica** | Mitigar (paso 3) y restaurar |
| 2 o más nodos caídos | **Crítica**: sin quórum, no hay lecturas ni escrituras | Restaurar un nodo **ya** (paso 4) |
| Una réplica de un servicio caída | **Aviso** si las demás atienden | Restaurar la réplica |

Abre un issue con la plantilla **Incidente** desde que empieza: hora de inicio, impacto y línea de
tiempo. Luego sirve para el postmortem (PLT-29).

## 3. Mitigar mientras el nodo sigue caído

- **No reinicies los otros nodos.** Si se cae un segundo nodo, se pierde el quórum.
- Si un servicio devuelve 5xx, revisa sus logs buscando errores de conexión:
  ```bash
  docker logs --since 5m <servicio> 2>&1 | grep -iE "AdminShutdown|not accepting clients|40001|40003"
  ```
  Si son conexiones viejas al nodo caído, reiniciar el servicio las renueva:
  `docker compose restart <servicio>`. La corrección de fondo es que el servicio reintente
  (ver *Requisitos para los servicios*).
- Si cayó una réplica de worker y la cola crece, levanta más:
  `docker compose up -d --scale notificaciones-worker=3`.

## 4. Restaurar

```bash
docker start nodo-centro                     # o el nodo caído; conserva sus datos en el volumen
docker start ated-notificaciones-worker-1    # o la réplica caída
```

Si el contenedor no arranca, revisa `docker logs nodo-centro`. Como último recurso, se recrea
desde el compose: `docker compose up -d nodo-centro`.

## 5. Verificar que terminó

1. `docker compose ps`: los 3 nodos `healthy`.
2. http://localhost:8404: los 3 servidores de `sql` en verde.
3. En Prometheus, ambas consultas deben dar `3` y `0`:
   `count(up{job="cockroachdb"} == 1)` y `sum(ranges_underreplicated)`.
4. `NodoBDCaido` deja de estar en *firing*.
5. `./scripts/verificar-salud.sh` termina sin fallas.

Se cierra el issue del incidente con la hora de fin. Si hubo impacto (5xx o SLO violado), se
escribe el postmortem sin culpa en `docs/postmortems/` (PLT-29).

## Ensayar el incidente

```bash
cd deploy
docker compose --profile eventos --profile notificaciones up -d
./scripts/simular-incidente.sh
```

El guion corre k6 contra el gateway y mide tres fases: línea base, caída de `nodo-centro` más un
worker, y recuperación. En la línea base y con el nodo caído lanza una campaña de 100 mensajes.
Deja la línea de tiempo y el veredicto en `deploy/simulacion/reportes/`. Criterios:

| Criterio | SLO |
|----------|-----|
| 0 respuestas 5xx en el gateway | SLO 3 |
| p95 ≤ 300 ms y errores < 1 % por endpoint (k6) | SLO 1 y 2 |
| La campaña termina con el nodo y una réplica caídos | — |
| `NodoBDCaido` se dispara | Detección |
| El cluster vuelve a 3 réplicas sin rangos sub-replicados | Recuperación |

Duración: ≈ 5 minutos. Variables: `ATED_SIM_BASE`, `ATED_SIM_CAIDA`, `ATED_SIM_RPS` y
`ATED_SIM_ENDPOINTS` (por defecto `ping,registrar-evento`).

**En la sustentación** (bloque 11–14 min): tablero de SLOs en Grafana y `http://localhost:8404`
en pantalla, y `./scripts/simular-incidente.sh` en la terminal.

## Requisitos para los servicios

Un nodo que se apaga corta sus conexiones. Para que el usuario no vea errores, cada servicio que
use CockroachDB debe:

- Validar las conexiones del pool antes de usarlas: `pool_pre_ping=True` en SQLAlchemy y
  `check=ConnectionPool.check_connection` en `psycopg_pool`. En Java, HikariCP ya lo hace.
- Reintentar la transacción ante `40001`, `40003`, `57P01` (`AdminShutdown`) y errores de
  conexión, con retroceso exponencial.

## Configuración de la plataforma que lo hace posible

| Dónde | Qué |
|-------|-----|
| `deploy/database/init/02-replicacion.sql` | Factor de replicación 3 |
| `deploy/database/init/04-apagado-ordenado.sql` | El nodo que se apaga avisa "no listo" 8 s antes de rechazar conexiones y espera 15 s a que los clientes cierren las suyas |
| `deploy/database/haproxy.cfg` | Solo envía tráfico a nodos con `/health?ready=1` en 200; `retries 3` y `redispatch` |
| `deploy/docker-compose.yml` | `stop_grace_period: 60s` en los nodos, para que `docker stop` les deje ceder sus leases |
| `deploy/observability/prometheus/reglas/slo.yml` | Alertas `NodoBDCaido` y `Errores5xxConNodoCaido` |
