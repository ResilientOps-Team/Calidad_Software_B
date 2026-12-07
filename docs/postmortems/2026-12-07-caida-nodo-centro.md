# Postmortem · Simulacro de caída de `nodo-centro` y de un worker de notificaciones

| | |
|---|---|
| **Fecha del incidente** | 2026-12-07 (simulacro, sin usuarios reales) |
| **Issue del incidente** | #39 (PLT-28) |
| **Severidad** | Simulacro de nivel **Crítica** según el [runbook](../runbooks/caida-nodo-bd.md): un nodo de BD y una réplica de servicio caídos a la vez |
| **Estado** | Borrador |

Registro completo de las tres corridas:
[simulaciones/2026-12-07-caida-nodo-centro.md](../runbooks/simulaciones/2026-12-07-caida-nodo-centro.md).

## 1. Resumen

Con el sistema bajo carga (20 peticiones por segundo, perfiles `eventos` y `notificaciones`), se
apagó `nodo-centro` de CockroachDB y se mató un worker de notificaciones. En la tercera corrida,
ya con la corrección de la plataforma, no hubo ninguna respuesta 5xx en 2 793 peticiones, la
alerta `NodoBDCaido` se disparó a los 86 s y el cluster volvió a tener 3 réplicas completas a los
25 s de encender el nodo. Quedó un criterio sin cumplir: la campaña de la línea base devolvió 500
por una conexión vieja en el pool de `notificaciones`.

## 2. Impacto

| Qué | Dato |
|-----|------|
| Servicios afectados | `eventos-trazabilidad` (corridas 1 y 2) y `notificaciones` (corrida 3). Padrón y tablero no entraron en esas corridas; el padrón ya tiene `Dockerfile` (G2) y queda listo para la repetición. El motor (G3) tenía imagen y compose pero quedó fuera de los perfiles de carga: es interno (solo lo llama el padrón) y no usa la base de datos, así que la caída de un nodo no puede afectarlo directamente — sin cliente SQL ni `depends_on`; su resiliencia bajo carga está medida aparte (README del motor, prueba k6: p95 0.6 ms a 50 rps) |
| Peticiones afectadas | Corrida 2: 6 respuestas 500 en `eventos-trazabilidad` al apagarse el nodo. Corridas 1 y 2: 354 respuestas 503 por la consulta de indicadores. Corrida 3: 0 de 2 793 |
| SLO incumplido | Latencia (SLO 1) en las corridas 1 y 2, con los 3 nodos arriba, por `GET /api/v1/indicadores` |
| Duración de la caída | 120 s de ventana de caída por corrida (ver registro) |

## 3. Línea de tiempo (corrida 3)

| Tiempo | Evento | Fuente |
|--------|--------|--------|
| 00:02 | Empieza la carga de k6 a 20 peticiones/s | k6 |
| 01:05 | Línea base: p95 de 98 ms y 0 errores en `eventos-trazabilidad` | Prometheus |
| 01:05 | **Inicio del incidente:** se apaga `nodo-centro` y se mata el worker | Guion de simulación |
| 01:39 | `nodo-centro` apagado tras ceder sus leases (34 s) | Registro |
| 01:41 | Campaña de 100 mensajes completa con 1 worker y 2 nodos | API de campañas |
| 02:31 | Alerta `NodoBDCaido` disparada (86 s tras la caída) | Prometheus |
| 03:09 | **Recuperación:** se encienden el nodo y el worker | Guion de simulación |
| 03:16 | `nodo-centro` sano; HAProxy vuelve a enviarle tráfico | HAProxy |
| 03:34 | 3 nodos en Prometheus y 0 rangos sub-replicados (25 s) | Prometheus |
| 04:51 | Fin: 0 respuestas 5xx de 2 793 peticiones | Gateway |

## 4. Causas

- **Errores 500 al apagarse el nodo.** Al empezar a apagarse, CockroachDB rechazaba conexiones
  nuevas de inmediato, pero HAProxy tarda hasta 6 s (3 chequeos cada 2 s) en dejar de enviarle
  tráfico. En ese intervalo, las conexiones nuevas fallaban con
  `server is not accepting clients`. *Corregido.*
- **Consulta de indicadores que no escala.** `CalcularIndicadores` lee todos los eventos con
  `repositorio.listar()` y los agrega en Python. Con unos 3 200 eventos satura el único proceso
  del servicio; como `/health` también se atrasa, el gateway sacó al servicio y devolvió 503.
- **Conexión vieja en el pool de `notificaciones`.** El pool conservó una conexión a un nodo que
  ya se había apagado, y la transacción solo reintenta `SerializationFailure`, no
  `AdminShutdown`.
- **Por qué no se detectó antes:** el guion de simulación es la primera prueba con un nodo
  caído; hasta ahora solo se había probado con los 3 nodos arriba.

## 5. Qué salió bien, qué salió mal y dónde hubo suerte

- **Bien:** con el nodo caído el sistema siguió respondiendo; el cluster se recuperó solo y
  rápido; la alerta se disparó; el guion mide todo y deja el registro automáticamente.
- **Mal:** la consulta de indicadores incumple el SLO incluso sin incidente; el pool de
  `notificaciones` no se defiende de conexiones viejas; la alerta `Errores5xxConNodoCaido` pudo
  seguir activa hasta 5 minutos después de los 5xx que la dispararon.
- **Suerte:** `eventos-trazabilidad` ya usaba `pool_pre_ping=True`, por eso no sufrió el
  problema de conexiones viejas.

## 6. Acciones

| # | Acción | Grupo responsable | Issue | Fecha límite | Estado |
|---|--------|-------------------|-------|--------------|--------|
| 1 | Apagado ordenado del nodo (`04-apagado-ordenado.sql`) para evitar los 500 | G1 | #39 (PR #256) | — | Hecho |
| 2 | Calcular los indicadores en SQL (`GROUP BY`) o con una tabla precalculada | G4 | #NN | Por acordar | Pendiente |
| 3 | Pool de `notificaciones` con `check_connection` y reintento de `AdminShutdown` y `OperationalError` | G4 | #NN | Por acordar | Pendiente |
| 4 | Enviar los correos del worker a Mailpit en lugar de la simulación en memoria (`SmtpEnMemoria`) | G4 | #NN | Por acordar | Pendiente |
| 5 | Ajustar `Errores5xxConNodoCaido` para que no quede activa por 5xx antiguos | G1 | #NN | Por acordar | Pendiente |
| 6 | Repetir la simulación con padrón y tablero cuando tengan imagen; el perfil del padrón debe incluir una importación que llame a `/agrupar`, para que el motor (interno) también quede bajo carga durante la caída | G1, con G2, G3 y G5 | #59, #126 | — | Hecho para padrón y motor ([corrida 4](../runbooks/simulaciones/2026-12-07-caida-nodo-centro-con-padron.md): 0 de 4 392 respuestas 5xx, 1 170 llamadas a `/agrupar`). Tablero pendiente en APP-20 (#126) |
| 7 | Bajar el p95 de `POST /api/v1/importaciones` a 300 ms (en la corrida 4: 687 ms; el motor no es la causa) | G2 | #288 | Por acordar | Pendiente |
| 8 | Pasar `e2e/datos/minagri-muestra.csv` al formato del generador: el padrón le responde 422 y fallan CU-01, 02, 03 y 06 | G1, con G2 | #NN | Por acordar | Pendiente |

Las acciones quedan a cargo del grupo indicado en cada fila (ver PAD-24 #59, MOT-20, EVT-19 #106 y APP-20 #126).

### Participación de G2 (PAD-24)

- G2 participó en el registro del simulacro y en este postmortem (impacto, acción #6).
- El servicio `padron-ciudadano` ya publica imagen (`services/padron-ciudadano/Dockerfile`), requisito
  previo de la acción #6 para volver a correr el guion con padrón en el compose.
- Corrida 4 (PAD-24): se repitió el simulacro con el padrón y el motor bajo carga, incluida una
  importación que llama a `/agrupar`. 0 de 4 392 respuestas 5xx; la importación no cumple el p95
  (acción 7). Registro: [corrida 4](../runbooks/simulaciones/2026-12-07-caida-nodo-centro-con-padron.md).

## 7. Evidencia

- [Runbook de caída de un nodo](../runbooks/caida-nodo-bd.md)
- [Registro de las tres corridas](../runbooks/simulaciones/2026-12-07-caida-nodo-centro.md)
- [Corrida 4, con el padrón y el motor bajo carga](../runbooks/simulaciones/2026-12-07-caida-nodo-centro-con-padron.md) (PAD-24)
- Tablero **ATED · SLOs y burn rate** en Grafana y estado de HAProxy en `localhost:8404`