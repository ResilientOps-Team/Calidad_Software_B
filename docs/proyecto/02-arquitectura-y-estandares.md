# 2. Arquitectura y estándares

## 2.1 Vista general

```mermaid
flowchart TB
    subgraph Usuario
        APP[app-tablero<br/>Flutter web :8090]
    end

    GW[gateway<br/>Traefik :8080<br/>JWT + rutas]

    subgraph Servicios
        PAD[padron-ciudadano<br/>Java / Spring Boot :8081]
        MOT[motor-coincidencias<br/>C++ :8082]
        EVT[eventos-trazabilidad<br/>Python / FastAPI :8083]
        NOT[notificaciones<br/>Python / FastAPI :8084]
        WRK[notificaciones-worker<br/>x N réplicas]
    end

    subgraph Datos["Base de datos distribuida (3 réplicas de cada dato)"]
        N1[(nodo-norte)]
        N2[(nodo-centro<br/>"Lima")]
        N3[(nodo-sur)]
        N1 <--> N2 <--> N3 <--> N1
    end

    MQ[[RabbitMQ]]
    SMTP[Mailpit<br/>SMTP de pruebas]
    OBS[Prometheus + Grafana]

    APP --> GW
    GW --> PAD & EVT & NOT
    PAD -- normalizar / agrupar --> MOT
    NOT -- segmentar productores --> PAD
    NOT -- publica mensajes --> MQ
    MQ --> WRK --> SMTP
    EVT -- evento.registrado --> MQ
    PAD & EVT & NOT --> Datos
    OBS -. scrape /metrics .-> PAD & MOT & EVT & NOT & WRK
```

## 2.2 Componentes

| Componente | Stack | Responsable | Responsabilidad | Endpoints principales (`/api/v1`) |
|------------|-------|-------------|-----------------|-----------------------------------|
| `padron-ciudadano` | Java 21 · Spring Boot 3 · Maven | G2 | Importa fuentes heterogéneas, consolida un **ID único por persona**, guarda el linaje (de qué fuente vino cada dato) y expone segmentaciones | `POST /importaciones`, `GET /ciudadanos/{id}`, `GET /ciudadanos?dni=`, `GET /productores?cultivo=&region=`, `GET /calidad-datos` |
| `motor-coincidencias` | C++20 · CMake · CTest | G3 | Normaliza nombres (tildes, mayúsculas, apellidos juntos/separados) y calcula similitud (Jaro-Winkler, Levenshtein). Sin estado, alto rendimiento | `POST /normalizar`, `POST /comparar`, `POST /agrupar` (lote) |
| `eventos-trazabilidad` | Python 3.12 · FastAPI · pytest | G4 | Recibe eventos (p. ej. una atención médica), deriva ~20 datos (ubigeo por coordenadas, día, turno, especialidad…), los guarda y calcula indicadores | `POST /eventos`, `GET /eventos/{id}`, `GET /indicadores?nivel=region&desde=` |
| `notificaciones` + worker | Python 3.12 · FastAPI · pytest | G4 | Crea campañas segmentadas, encola un mensaje por destinatario y los workers los envían; reporta avance y throughput | `POST /campanas`, `GET /campanas/{id}` |
| `app-tablero` | Flutter 3 (web) · Dart | G5 | Tablero de control: indicadores, padrón, campañas, estado de nodos | — (consume el gateway) |
| Chasis, gateway, despliegue | YAML, Docker, Bash/Python | G1 | Estándares, librerías base, CI/CD, BD distribuida, broker, observabilidad | — |

## 2.3 El chasis como "enchufe estándar"

El video critica que cada entidad del Estado invente su propio enchufe. Nuestro chasis hace lo
contrario: **define el estándar una sola vez** y cada stack lo implementa en una librería pequeña.
Una **prueba de conformidad** (`chassis/tests/`) se ejecuta en CI contra cada servicio y falla si
alguno no cumple.

| Aspecto | Estándar obligatorio | Carpeta |
|---------|----------------------|---------|
| Salud | `GET /health` → `200 {"status":"UP","service","version","node"}` en < 200 ms; `GET /ready` comprueba dependencias | `cross-cutting/health-check` |
| Métricas | `GET /metrics` en formato Prometheus; mínimo `http_requests_total`, `http_request_duration_seconds` (histograma) con etiquetas `service`, `route`, `status` | `cross-cutting/metrics` |
| Logs | Una línea JSON por evento a stdout: `timestamp` (ISO-8601 UTC), `level`, `service`, `version`, `node`, `trace_id`, `message` | `cross-cutting/logging` |
| Trazabilidad | Cabecera W3C `traceparent`; si no llega se genera; se propaga en toda llamada saliente y en los mensajes del broker | `cross-cutting/tracing` |
| Errores | JSON *Problem Details* (RFC 9457): `type`, `title`, `status`, `detail`, `trace_id` | `infrastructure/http` |
| Seguridad | `Authorization: Bearer <JWT>` en toda API no pública; roles `operador`, `funcionario`, `autoridad`; sin secretos en el código | `cross-cutting/security` |
| Configuración | Solo variables de entorno con prefijo `ATED_` (12-factor); `.env.example` versionado, `.env` nunca | `cross-cutting/config` |
| Tolerancia a fallos | Timeout ≤ 2 s, 3 reintentos con backoff y circuit breaker que abre tras 5 fallos en llamadas entre servicios | `cross-cutting/circuit-breaker` |
| Descubrimiento | Por nombre DNS de Docker Compose (`http://motor-coincidencias:8082`); nada de IPs fijas | `cross-cutting/service-discovery` |
| Contratos | OpenAPI 3 por servicio en `services/<servicio>/api/openapi.yaml`, diseñado **antes** de implementar | `infrastructure/http` |
| Contenedores | Dockerfile multi-etapa, usuario no root, `HEALTHCHECK`, imagen base fijada por versión | `build-logic/docker` |

Estos estándares se alinean con los requisitos ya definidos en el
[módulo 1](../criterios-calidad-costos/01-criterios-y-requisitos-de-calidad.md) (RNF-FIA-01,
RNF-SEG-01, RNF-MAN-03, etc.).

## 2.4 Datos distribuidos: "la data en tres lugares"

- **CockroachDB** con 3 nodos (`nodo-norte`, `nodo-centro`, `nodo-sur`) y factor de replicación 3:
  cualquier nodo puede caer y las lecturas/escrituras continúan (se requiere mayoría, 2 de 3).
  Es compatible con el protocolo de PostgreSQL, así que Java (JDBC) y Python (psycopg) se conectan
  sin drivers especiales.
- Cada servicio tiene **su propia base de datos lógica** (`padron`, `eventos`, `notificaciones`);
  ningún servicio lee las tablas de otro, se comunican por API o por mensajes.
- Migraciones versionadas: Flyway (Java) y Alembic (Python).
- Los servicios se conectan mediante un balanceador (HAProxy) a los 3 nodos, de modo que la caída
  de uno es transparente.

## 2.5 Estructura de carpetas objetivo

Se mantiene la estructura actual del chasis y se agregan las piezas que faltan:

```
.
├── .github/
│   ├── workflows/                 # CI por servicio (filtros por ruta) + workflows de calidad
│   ├── ISSUE_TEMPLATE/            # bug, tarea, deuda técnica, incidente
│   ├── pull_request_template.md
│   └── CODEOWNERS
├── chassis/
│   ├── build-logic/
│   │   ├── ci/                    # workflows reutilizables (workflow_call) por stack
│   │   └── docker/                # imágenes base por stack
│   ├── cross-cutting/<aspecto>/   # ESTANDAR.md de cada aspecto (sección 2.3)
│   ├── infrastructure/            # convenciones de BD, broker y HTTP
│   ├── libs/                      # NUEVO: implementación del estándar por stack
│   │   ├── java/   (G2)  ├── cpp/ (G3)  ├── python/ (G4)  └── dart/ (G5)
│   └── tests/                     # prueba de conformidad que se corre contra cada servicio
├── service-template/              # plantilla (se mantiene como referencia)
├── services/
│   ├── padron-ciudadano/          # reemplaza a service-a
│   ├── motor-coincidencias/
│   ├── eventos-trazabilidad/
│   ├── notificaciones/
│   └── app-tablero/
│       └── (cada uno con src/{api,application,domain}, api/openapi.yaml, tests/, Dockerfile, README.md)
├── e2e/                           # escenarios BDD end-to-end entre servicios
├── deploy/
│   ├── docker-compose.yml         # todo el sistema con una orden
│   ├── database/                  # cluster de 3 nodos + HAProxy
│   └── observability/             # Prometheus, Grafana, reglas de SLO
├── data/
│   ├── generador/                 # script de datos sintéticos
│   └── ubigeo/                    # catálogo INEI (público)
└── docs/
    ├── adr/                       # decisiones de arquitectura
    ├── criterios-calidad-costos/  # módulo 1 (existente)
    ├── postmortems/
    └── proyecto/                  # este plan
```

## 2.6 Puertos

| Servicio | Puerto | Servicio | Puerto |
|----------|:------:|----------|:------:|
| gateway | 8080 | app-tablero | 8090 |
| padron-ciudadano | 8081 | RabbitMQ (UI) | 15672 |
| motor-coincidencias | 8082 | CockroachDB (SQL / UI) | 26257 / 8088 |
| eventos-trazabilidad | 8083 | Prometheus / Grafana | 9090 / 3000 |
| notificaciones | 8084 | Mailpit (UI) | 8025 |

## 2.7 Decisiones de arquitectura (ADR) iniciales

Cada decisión se registra en `docs/adr/NNNN-titulo.md` (contexto, decisión, consecuencias).

| ADR | Decisión |
|-----|----------|
| 0001 | Monorepo con patrón Microservice Chassis |
| 0002 | Un stack por servicio, según el temario (Java, C++, Python, Dart) |
| 0003 | CockroachDB de 3 nodos como base de datos distribuida |
| 0004 | RabbitMQ como broker de mensajes |
| 0005 | W3C `traceparent` y logs JSON como estándar de observabilidad |
| 0006 | Contratos OpenAPI primero (*contract-first*) |
| 0007 | Versionado semántico independiente por servicio |
