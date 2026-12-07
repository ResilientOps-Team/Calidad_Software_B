# Observabilidad · Prometheus + Grafana (PLT-26)

Se levanta con el resto del sistema (`cd deploy && docker compose up -d`):

| Herramienta | URL | Acceso |
|-------------|-----|--------|
| Grafana | http://localhost:3000 | Tableros sin iniciar sesión; `admin` / `ated-dev` para administrar |
| Prometheus | http://localhost:9090 | Consultas, *targets* (`Status → Targets`) y alertas (`Alerts`) |
| Loki | http://localhost:3100 | Logs de todos los contenedores (se consultan desde Grafana) |

## Qué hay en esta carpeta

```
observability/
├── prometheus/
│   ├── prometheus.yml       # qué se consulta y cada cuánto (15 s)
│   └── reglas/slo.yml       # SLIs, SLOs, burn rate y alertas
├── loki/loki.yml            # almacenamiento de logs (7 días)
├── promtail/promtail.yml    # recolecta la salida de cada contenedor del proyecto
└── grafana/
    ├── provisioning/        # fuente de datos y carga automática de tableros
    └── dashboards/          # tableros versionados (JSON)
        ├── slos.json                      # ATED · SLOs y burn rate (página de inicio)
        ├── servicios.json                 # ATED · Servicios
        ├── g2-padron-ciudadano.json       # ATED · G2 · Padrón (PAD-23)
        ├── g4-eventos-notificaciones.json # ATED · G4 · Eventos/notif. (EVT-18)
        └── logs.json                      # ATED · Logs y trazas
```

Los tableros se cargan desde el repositorio y Grafana no guarda cambios hechos en la interfaz.
Para modificarlos: edita en Grafana, usa *Share → Export → Save to file* y reemplaza el JSON aquí.

## Qué se mide

| Job | Targets | Métricas |
|-----|---------|----------|
| `gateway` | Traefik (`gateway:8082`, interno) | Peticiones, códigos y latencia por entrypoint y por servicio |
| `servicios` | padrón, motor, eventos, notificaciones, emisor de tokens | Estándar del chasis: `http_requests_total`, `http_request_duration_seconds` |
| `cockroachdb` | `nodo-norte`, `nodo-centro`, `nodo-sur` | `/_status/vars` de cada nodo |
| `rabbitmq` | `rabbitmq:15692` | Colas y mensajes |

Un componente que aún no se levanta aparece como **DOWN** en el tablero y como `up == 0` en
Prometheus. Cuando su grupo lo sume al compose pasa a **UP** sin tocar nada aquí.

## SLOs

| # | SLO | SLI | Presupuesto de error |
|---|-----|-----|----------------------|
| 1 | Disponibilidad del gateway ≥ 99 % | Respuestas del entrypoint `web` que no son 5xx | 1 % |
| 2 | p95 de `/api/v1/*` ≤ 300 ms | Peticiones a padrón, eventos y notificaciones que tardan ≤ 0,3 s | 5 % |
| 3 | 0 errores 5xx al caer un nodo de BD | 5xx del gateway mientras `up{job="cockroachdb"}` < 3 | 0 |
| 4 | 99 % de mensajes de campaña en < 60 s | Pendiente de las métricas del worker de notificaciones (G4) | 1 % |

Los SLOs vienen del módulo 7 de [04-plan-por-modulos.md](../../docs/proyecto/04-plan-por-modulos.md).

### Burn rate

**Burn rate** = tasa de error observada / presupuesto de error.

- `1`: el presupuesto se gasta exactamente en los 30 días del SLO.
- `6`: se agota en unos 5 días → alerta lenta (`severity: aviso`).
- `14,4`: se agota en unos 2 días → alerta rápida (`severity: critica`).

Cada alerta exige que **una ventana larga y una corta** superen el umbral a la vez (1 h y 5 m
para la rápida; 6 h y 30 m para la lenta). La larga evita alertar por un pico aislado y la
corta hace que la alerta se apague en cuanto el problema se corrige.

Reglas grabadas principales (en `reglas/slo.yml`):

| Regla | Qué es |
|-------|--------|
| `ated:gateway_disponibilidad:ratio_rate1h` | Disponibilidad del gateway en la última hora |
| `ated:gateway_burn_rate:{5m,30m,1h,6h}` | Burn rate del SLO 1 |
| `ated:api_burn_rate:{5m,30m,1h,6h}` | Burn rate del SLO 2 |
| `ated:servicio_latencia_p95:5m` | p95 de `/api/v1/*` por servicio |
| `ated:servicio_errores:ratio_rate5m` | Tasa de 5xx por servicio |

Alertas: `SLODisponibilidadQuemaRapida`, `SLODisponibilidadQuemaLenta`, `SLOLatenciaQuemaRapida`,
`SLOLatenciaQuemaLenta`, `NodoBDCaido`, `ServicioCaido` (solo si estuvo arriba en la última
hora) y `Errores5xxConNodoCaido`.

## Logs y búsqueda por `trace_id` (PLT-27)

Promtail lee la salida estándar de **cada contenedor del proyecto `ated`** y la envía a Loki,
con las etiquetas `servicio`, `contenedor` y `level`. No hay que configurar nada por servicio:
basta con que escriba sus logs como una línea JSON con `trace_id`
([estándar de logs](../../chassis/cross-cutting/logging/ESTANDAR.md)). El `trace_id` no es una
etiqueta (tendría demasiados valores distintos): se busca dentro de la línea.

**Seguir una petición:**

```bash
./scripts/seguir-traza.sh                      # manda una petición de prueba y la sigue
./scripts/seguir-traza.sh 4bf92f3577b34da6...  # sigue una traza existente
```

```
Recorrido de la petición 0af7651916cd43dd8448eb211c80319c
  09:42:47.979  emisor-tokens          GET /verificar 200
  09:42:47.984  gateway                POST /api/v1/eventos → 201

La petición pasó por 2 servicio(s): emisor-tokens, gateway
```

O en Grafana, tablero **ATED · Logs y trazas**: se pega el `trace_id` y se ven los servicios
que tocó la petición y sus líneas en orden. Consulta LogQL equivalente:
`{proyecto="ated"} |= "<trace_id>"`.

Qué aparece hoy en una traza:

| Componente | Cómo deja el `trace_id` |
|------------|-------------------------|
| `gateway` | Su access log guarda la cabecera `traceparent` de cada petición |
| `emisor-tokens` | Log JSON en cada validación de token |
| padrón, motor, eventos, notificaciones | En cuanto usen la librería de logs del chasis de su stack (por ejemplo, `chassis/libs/python`, PR #169); no hay que tocar Loki |

## Para la demo

1. Abre http://localhost:3000: entra directo a **ATED · SLOs y burn rate**.
2. Genera tráfico, por ejemplo con el script k6 de PLT-25.
3. Apaga un nodo (`./scripts/probar-caida-nodo.sh` de PLT-14, o `docker stop nodo-centro`):
   en el panel del SLO 3 los nodos bajan a 2 y los errores 5xx deben seguir en 0.
4. En Prometheus → *Alerts* aparece `NodoBDCaido` a los ~30 s.
5. Con `./scripts/seguir-traza.sh` se muestra el recorrido de una petición por los servicios.
