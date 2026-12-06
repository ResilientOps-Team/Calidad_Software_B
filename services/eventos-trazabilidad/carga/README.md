# Pruebas de carga de eventos-trazabilidad (EVT-17)

[`locustfile.py`](locustfile.py) genera tráfico realista sobre la API de eventos:

| Tarea | Petición | Peso |
|-------|----------|:----:|
| Registrar una atención | `POST /api/v1/eventos` (coordenadas dentro del Perú) | 6 |
| Consultar un evento ya registrado | `GET /api/v1/eventos/{id}` | 3 |
| Indicadores del tablero | `GET /api/v1/indicadores?nivel=region\|provincia\|distrito` | 1 |

Al terminar compara **cada endpoint** con el SLO del módulo 7 (**p95 ≤ 300 ms** y **errores
< 1 %**) y sale con código **1** si alguno no se cumple, así sirve de compuerta en CI.

## Ejecutar

```bash
cd services/eventos-trazabilidad
pip install -e ".[carga]"
uvicorn main:app --app-dir src --port 8083          # en otra terminal

locust -f carga/locustfile.py --host http://localhost:8083 --headless \
    -u 50 -r 10 -t 1m --csv carga/reportes/eventos
```

Sin `--headless` abre la interfaz web en <http://localhost:8089>. Contra el gateway del sistema
levantado, usa `--host http://localhost:8080`.

| Variable | Por defecto | Para qué |
|----------|-------------|----------|
| `ATED_SLO_P95_MS` | `300` | p95 máximo por endpoint (ms) |
| `ATED_SLO_ERRORES` | `0.01` | Proporción máxima de errores |

## Resultado de referencia

Servicio en un solo proceso (uvicorn), repositorio **en memoria**, Windows 11, 50 usuarios,
45 s, 146 peticiones/s en total:

| Endpoint | Peticiones | p95 | p99 | Errores |
|----------|-----------:|----:|----:|--------:|
| `POST /api/v1/eventos` | 3 923 | 25 ms | 2 000 ms | 0 % |
| `GET /api/v1/eventos/{id}` | 1 872 | 20 ms | 41 ms | 0 % |
| `GET /api/v1/indicadores` | 651 | 34 ms | 2 000 ms | 0 % |

Cumple el SLO con margen. El p99 de ~2 s del `POST` y de los indicadores son unas pocas
peticiones lentas (máximo de 2,1 s) que no se investigaron; el p95, que es el SLO, queda muy por debajo.
Este número **no incluye CockroachDB ni RabbitMQ**: se midió con el repositorio en memoria. La
persistencia en CockroachDB ya existe (EVT-09, `ATED_REPOSITORIO=cockroach`); hay que volver a
medir con ella y con la publicación en RabbitMQ (EVT-10, `ATED_PUBLICADOR=rabbitmq`).

## Experimento de escalabilidad de notificaciones (pendiente)

El criterio de EVT-17 pide un gráfico de **mensajes/s vs. número de workers** (1, 3 y 5). Necesita
el worker real consumiendo de RabbitMQ (NOT-04, PR #132) y el broker levantado (`docker compose`
del directorio `deploy/`). Plan:

1. Crear una campaña de 100 000 destinatarios (`POST /api/v1/campanas`) con N workers
   (`docker compose up --scale notificaciones-worker=N`).
2. Medir `rate(notificaciones_entrega_segundos_count[1m])` en Grafana (tablero
   *ATED · G4 · Eventos y notificaciones*) hasta vaciar la cola.
3. Repetir para N = 1, 3 y 5 y graficar mensajes/s contra N.
