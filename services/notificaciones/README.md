# notificaciones

"Avisar a 300 000 productores de fresa en segundos". Una campaña elige a sus destinatarios en el
padrón, encola un mensaje por cada uno en RabbitMQ y los workers los envían por correo (Mailpit).
Los workers escalan horizontalmente.

> **Estado: esqueleto (NOT-01).** El contrato v1 está completo. La API ya valida las peticiones
> según el contrato, pero `POST /api/v1/campanas` y `GET /api/v1/campanas/{id}` responden
> `501 No implementado` hasta NOT-03 y NOT-05. El worker arranca y se detiene limpiamente, pero
> todavía no consume la cola (NOT-04).

## Estructura

```
api/openapi.yaml      # contrato v1 (NOT-01)
src/
├── domain/           # estados de campaña y marcadores de la plantilla
├── application/      # casos de uso (NOT-03, NOT-05)
├── infrastructure/   # configuración ATED_*, logs JSON y traceparent
├── api/              # FastAPI: rutas, esquemas y errores RFC 9457
├── worker/           # python -m worker
└── main.py
tests/
├── unit/             # dominio e infraestructura
├── api/              # salud, traceparent, errores y validación
├── contrato/         # el contrato y la app no divergen
└── worker/
```

## Uso

```bash
python -m venv .venv
pip install -e ".[dev]"
pytest
uvicorn main:app --app-dir src --port 8084   # API
python -m worker                             # worker (desde src/, o con el paquete instalado)
```

Una sola imagen Docker sirve para los dos procesos: la API es el `CMD` por defecto y el worker
se lanza con `command: ["python", "-m", "worker"]`, como ya lo define `deploy/docker-compose.yml`
(perfil `notificaciones`, `ATED_WORKERS` réplicas).

## Endpoints

| Método | Ruta | Estado |
|--------|------|--------|
| GET | `/health` | Listo |
| GET | `/ready` | Responde 200; comprobará BD y RabbitMQ con NOT-03/NOT-04 |
| POST | `/api/v1/campanas` | Valida el cuerpo (422); responde 501 hasta NOT-03 |
| GET | `/api/v1/campanas/{campana_id}` | Valida el id (422); responde 501 hasta NOT-05 |

## Contrato (NOT-01)

El contrato v1 está en [`api/openapi.yaml`](api/openapi.yaml) (OpenAPI 3.1) y espera la
aprobación de G5 (APP-03), que lo consume desde el tablero.

- `POST /api/v1/campanas` responde **`202 Accepted`** de inmediato, con la cabecera `Location` y
  la campaña en estado `pendiente`. El padrón y el envío se procesan en segundo plano.
- La campaña tiene `criterios` (`cultivo`, `region`; al menos uno), que se traducen a
  `GET /productores?cultivo=&region=` del padrón. También tiene un `mensaje` (`asunto`,
  `cuerpo`) con los marcadores `{nombres}`, `{cultivo}` y `{region}`; un marcador distinto
  responde 422.
- `GET /api/v1/campanas/{campana_id}` devuelve el `estado` y el `avance`: `total`, `enviados`,
  `fallidos`, `pendientes` y `mensajes_por_segundo` (lo que pide NOT-05 para el tablero).
- Si el padrón cae, la campaña pasa a `en_espera`, nunca a un 5xx (RNF-NOT-04).

| Estado | Significado |
|--------|-------------|
| `pendiente` | Creada; aún no consulta el padrón |
| `en_espera` | El padrón no responde; se reintenta sola |
| `encolando` | Consulta el padrón por páginas y encola; `total` crece |
| `enviando` | Todo está encolado; los workers envían |
| `completada` | `enviados + fallidos = total` |

`tests/contrato/test_openapi.py` falla si el contrato y el código divergen. Comprueba que:

- el YAML sea un OpenAPI 3.1 válido;
- la app y el contrato expongan las mismas operaciones;
- los estados y marcadores coincidan con el dominio;
- los ejemplos sean válidos tanto contra el esquema del contrato como contra los modelos de la
  app;
- los errores reales cumplan el esquema `Problema`.

### Para revisar con otros grupos

- **G5:** ¿el `avance` alcanza para el tablero, o hace falta un `GET /api/v1/campanas` (lista)?
  Agregarlo después no rompería el contrato.
- **G2:** el formato de `region` (hoy, nombre del departamento como en `data/ubigeo/`) y de
  `cultivo` debe coincidir con `GET /productores` cuando exista el contrato del padrón (PAD-03).

## Estándares del chasis

| Estándar | Estado |
|----------|--------|
| Salud (`/health`, `/ready`) | ✓ `/health` responde en ~20 ms; `/ready` sin comprobar dependencias todavía |
| Errores RFC 9457 con `trace_id` | ✓ incluso en 404 y 405 de rutas inexistentes |
| `traceparent` | ✓ lo genera o lo reutiliza; vuelve en cada respuesta |
| Logs JSON (7 campos) | ✓ en el worker; los logs de acceso de uvicorn aún no (EVT-05) |
| Métricas `/metrics` | Pendiente (EVT-05, librería del chasis) |
| JWT | Lo valida el gateway (PLT-15); el servicio lo hará con EVT-05 |
| Configuración `ATED_*` | ✓ ver [`.env.example`](.env.example); sin credenciales en el código |
| Contenedor | ✓ multi-etapa, usuario no root, `HEALTHCHECK`, imagen base fijada |

Resultado de la prueba de conformidad (`python -m conformidad http://127.0.0.1:8084`) contra el
esqueleto: health, ready, errores y las dos de `traceparent` en OK; `metricas` falla hasta EVT-05.

## Configuración

| Variable | Por defecto | Uso |
|----------|-------------|-----|
| `ATED_SERVICE_NAME` | `notificaciones` | `notificaciones-worker` en el worker |
| `ATED_SERVICE_VERSION` | `0.1.0` | |
| `ATED_NODO` | `centro` | |
| `ATED_PORT` | `8084` | Solo la imagen Docker |
| `ATED_RABBITMQ_URL` | `amqp://localhost:5672/` | Con usuario y contraseña en Compose |
| `ATED_SMTP_HOST`, `ATED_SMTP_PORT` | `localhost`, `1025` | Mailpit |
| `ATED_PADRON_URL` | `http://localhost:8081` | |

## Calidad

Requisitos RNF-NOT-01 a RNF-NOT-08:
[g4-eventos-notificaciones.md](../../docs/criterios-calidad-costos/requisitos-servicios/g4-eventos-notificaciones.md).
`pytest` exige cobertura ≥ 70 % (`--cov-fail-under=70`); mypy es estricto en `domain`.
