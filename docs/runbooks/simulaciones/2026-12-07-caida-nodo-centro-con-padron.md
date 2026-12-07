# Simulación · caída de `nodo-centro` con el padrón y el motor bajo carga (2026-12-07)

Repetición del [simulacro de la mañana](2026-12-07-caida-nodo-centro.md) para cerrar la parte de
G2 de la acción 6 del [postmortem](../../postmortems/2026-12-07-caida-nodo-centro.md) (PAD-24,
#59): esta vez el padrón está en el compose y en la carga, y el perfil incluye una importación
que obliga al padrón a llamar al motor (`POST /api/v1/agrupar`), así que el motor (interno)
también trabaja durante la caída.

- **Guion:** `deploy/scripts/simular-incidente.sh` con
  `ATED_SIM_ENDPOINTS=ping,registrar-evento,ciudadano,productores,importar` (línea base 60 s,
  caída 120 s, 20 peticiones/s).
- **Entorno:** laptop con Windows 11 y Docker Desktop (16 CPU, 7 GB para Docker), compose
  completo con los perfiles `eventos` y `notificaciones`, rama `test/padron-simulacro-pad24`.
- **Incidente:** `docker stop nodo-centro` y `docker kill ated-notificaciones-worker-1`, igual
  que en las corridas anteriores.

## Resultado

| | Criterio | Resultado |
|:-:|----------|-----------|
| ✅ | 0 respuestas 5xx con un nodo caído (SLO 3) | 0 de 4 392 peticiones en el gateway |
| ❌ | p95 ≤ 300 ms y errores < 1 % (SLO 1 y 2) | Solo falla `importar`: p95 687 ms (hallazgo 1). El resto cumple |
| ✅ | Campaña completa en la línea base | 100/100 mensajes en 5 s |
| ✅ | Campaña completa con el nodo y una réplica caídos | 100/100 mensajes en 1 s con 1 worker |
| ✅ | Detección | `NodoBDCaido` a los 101 s de la caída |
| ✅ | Recuperación | `nodo-centro` sano a los 7 s de encenderlo; 3 réplicas completas a los 30 s |

El padrón siguió respondiendo con el nodo caído: ninguna respuesta 5xx y ninguna importación
quedó `pendiente`. El motor atendió **1 170 llamadas a `/api/v1/agrupar`**, todas con 200.

### Carga (k6, 5 398 peticiones en 270 s)

| Endpoint | Petición | p95 | p99 | Errores | SLO |
|----------|----------|----:|----:|--------:|:---:|
| ping | `GET /ping` | 1.3 ms | 2.3 ms | 0.00 % | ✅ |
| registrar-evento | `POST /api/v1/eventos` | 108.9 ms | 1102.0 ms | 0.00 % | ✅ |
| ciudadano | `GET /api/v1/ciudadanos?dni=00000001` | 14.4 ms | 24.3 ms | 0.00 % | ✅ |
| productores | `GET /api/v1/productores?cultivo=fresa&region=AREQUIPA` | 18.8 ms | 33.1 ms | 0.19 % | ✅ |
| importar | `POST /api/v1/importaciones` (CSV de 4 filas, llama al motor) | 687.2 ms | 1298.9 ms | 0.09 % | ❌ |

Los errores de `productores` e `importar` (unas 2 y 1 peticiones) no son 5xx: el gateway no registró
ninguno. Son respuestas que k6 no recibió a tiempo durante el cambio de nodo.

### Línea de tiempo

| Tiempo | Evento |
|--------|--------|
| 00:02 | Carga k6 a 20 peticiones/s durante 270 s (`ping`, `registrar-evento`, `ciudadano`, `productores`, `importar`) |
| 00:12 | Línea base · HAProxy envía SQL a los 3 nodos · alertas: ninguna |
| 00:17 | Línea base · campaña de 100 mensajes completada en 5 s |
| 01:07 | Línea base · `eventos-trazabilidad`: p95 99 ms · 234 × 201 |
| 01:08 | Línea base · `padron-ciudadano`: p95 284 ms · 251 × 200, 236 × 201, 241 × 404 |
| 01:08 | **Incidente:** `docker stop nodo-centro` y `docker kill ated-notificaciones-worker-1` |
| 01:47 | `nodo-centro` apagado (cedió sus leases en 39 s) · HAProxy envía SQL a `nodo-norte` y `nodo-sur` |
| 01:48 | Campaña de 100 mensajes con 1 worker completada en 1 s |
| 02:10 | Con el nodo caído · `eventos-trazabilidad`: p95 193 ms · 234 × 201 |
| 02:11 | Con el nodo caído · `padron-ciudadano`: p95 480 ms · 245 × 200, 234 × 201, 245 × 404, 0 × 500 |
| 02:49 | Alerta **NodoBDCaido** disparada a los 101 s de la caída |
| 03:10 | **Recuperación:** `docker start nodo-centro ated-notificaciones-worker-1` |
| 03:17 | `nodo-centro` sano de nuevo en 7 s |
| 03:40 | 3 nodos en Prometheus y 0 rangos sub-replicados a los 30 s |
| 03:41 | Recuperado · `padron-ciudadano`: p95 296 ms · 0 × 500 |
| 04:51 | Gateway: 0 respuestas 5xx de 4 392 peticiones |

Los `404` de `ciudadano` son esperados: el DNI `00000001` del catálogo de k6 no está en el
padrón, y el contrato responde 404 (k6 lo cuenta como válido).

## Cambios para poder correrla

- `deploy/carga/gateway.js`: nuevo endpoint `importar` (multipart, acepta 201 y 202). El CSV usa
  el formato del generador y tiene una fila repetida **sin DNI**: el padrón solo llama al motor
  cuando hay registros sin DNI con la misma fecha de nacimiento (`PoliticaFusion`), así que un
  duplicado con DNI no lo habría puesto bajo carga.
- `deploy/scripts/simular-incidente.sh`: si algún endpoint de k6 es del padrón, comprueba antes
  que el padrón y el motor estén sanos y registra el p95 y los códigos del padrón en la línea de
  tiempo, igual que con eventos.

## Hallazgos

### 1. La importación no cumple el p95 de 300 ms (G2, `padron-ciudadano`)

`POST /api/v1/importaciones` tiene p95 de 687 ms en toda la corrida. Con los 3 nodos arriba ya
estaba en el límite (en una prueba previa de 20 s a 5 importaciones/s: p95 373 ms), y empuja el
p95 de todo el servicio a 480 ms con el nodo caído. El motor no es la causa: sus 1 170 llamadas a
`/agrupar` tardaron menos de 25 ms cada una. El tiempo se va en las escrituras del lote en la
base distribuida. RNF-EFI-01 pide p95 ≤ 300 ms en todas las APIs; RNF-PAD-04 solo mide las
consultas, que sí cumplen con margen (14 ms y 19 ms).

### 2. El CSV de los escenarios E2E no tiene el formato que el padrón acepta (G1 con G2)

`e2e/datos/minagri-muestra.csv` usa columnas `dni,nombres,apellidos,region,…` separadas por
coma. El padrón responde **422** a ese archivo: espera las columnas del generador
(`CODIGO;NRO_DOCUMENTO;APELLIDOS;NOMBRES;FEC_NACIMIENTO;…`, separadas por `;`). Los escenarios
CU-01, CU-02, CU-03 y CU-06 suben ese archivo, así que fallan contra el compose actual.

### 3. El tablero sigue fuera de la carga (G5)

`app-tablero` estuvo levantado y sano, pero es una app web estática: k6 no le manda tráfico. Su
parte de la acción 6 queda en APP-20 (#126).
