# Librería del chasis en Python (`ated_chasis`)

Implementa los estándares de [`chassis/cross-cutting/`](../../cross-cutting/) para los servicios
Python (`eventos-trazabilidad`, `notificaciones`): **salud**, **métricas Prometheus**,
**logs JSON**, **`traceparent` W3C**, **errores RFC 9457**, **JWT** y **configuración `ATED_*`**
(EVT-05).

Igual que la [librería de C++](../cpp/README.md), tiene dos partes:

- **Núcleo** (`ated_chasis`): solo usa la biblioteca estándar y se prueba sin red.
- **Adaptador para FastAPI** (`ated_chasis.adaptador_fastapi`): necesita el extra `fastapi`.

El servidor de ejemplo pasa la prueba de conformidad del chasis (PLT-11): **7/7, CONFORME**.

## Uso

```bash
pip install -e "chassis/libs/python[fastapi]"
```

```python
from fastapi import FastAPI
from ated_chasis import leer_config
from ated_chasis.adaptador_fastapi import instalar_chasis

app = FastAPI()
chasis = instalar_chasis(
    app,
    leer_config("eventos-trazabilidad", "0.1.0", 8083),
    comprobaciones={"bd": bd_responde, "broker": broker_responde},  # para /ready
)
```

Con esa llamada el servicio queda así:

| Estándar | Qué agrega |
|----------|------------|
| Salud | `GET /health` (200 `UP`) y `GET /ready` (200, o 503 `DOWN` si falla una comprobación o el servicio se está apagando) |
| Métricas | `GET /metrics`: `http_requests_total` y el histograma `http_request_duration_seconds` con `service`, `route` y `status` |
| Logs | Todos los logs del proceso, incluidos los de uvicorn, en una línea JSON con los 7 campos; una línea por petición: `GET /api/v1/eventos/{evento_id} 200 12.3 ms` |
| Trazabilidad | Lee o genera `traceparent`, lo devuelve en cada respuesta y lo deja disponible para las llamadas salientes |
| Errores | 404, 405, 422 y 500 en *Problem Details* con `trace_id` |
| Seguridad | Exige un JWT válido en `/api/*`: sin token, 401 |

`/health`, `/ready` y `/metrics` no exigen token. `/metrics` no aparece en el OpenAPI del
servicio, así que no altera las pruebas de contrato que comparan las operaciones.

## Configuración

`leer_config(servicio, version, puerto)` recibe los valores por defecto del servicio y los
reemplaza con los de las variables de entorno:

| Variable | Si falta o está vacía |
|----------|-----------------------|
| `ATED_SERVICE_NAME` | El nombre que pasa el servicio |
| `ATED_SERVICE_VERSION` | La versión que pasa el servicio |
| `ATED_NODO` | `local` |
| `ATED_PORT` | El puerto que pasa el servicio. Debe ser un entero de 1 a 65535; si no, `ErrorDeConfig` |
| `ATED_JWT_SECRET` | Sin secreto. Si hay rutas protegidas, `instalar_chasis` lanza `ErrorDeConfig` y el servicio no arranca |
| `ATED_JWT_ISSUER` | `ated-dev` |

## Seguridad (JWT)

Valida los tokens del **emisor de desarrollo del gateway** (PLT-15, PR #160): HS256 con
`ATED_JWT_SECRET` y los claims `iss`, `sub`, `rol` (`operador`, `funcionario` o `autoridad`),
`iat` y `exp`. Rechaza `alg: none` y cualquier otro algoritmo, una firma inválida, otro emisor, un
token vencido, un rol desconocido y un `sub` vacío.

```python
from typing import Annotated
from fastapi import Depends
from ated_chasis import Usuario
from ated_chasis.adaptador_fastapi import requiere_rol

@app.post("/api/v1/campanas", dependencies=[Depends(requiere_rol("autoridad"))])  # 403 si no
def crear(): ...

@app.get("/api/v1/perfil")
def perfil(usuario: Annotated[Usuario, Depends(requiere_rol())]):  # cualquier rol
    return {"id": usuario.id, "rol": usuario.rol}
```

- Sin token o con un token inválido: **401** con `WWW-Authenticate: Bearer` y el motivo en
  `detail`. Rol no permitido: **403**.
- `prefijos_protegidos=("/api/",)` es el valor por defecto. Un servicio interno, como el motor,
  usa `prefijos_protegidos=()`.
- `emitir_jwt(usuario, rol, secreto)` crea tokens iguales a los del gateway. Es solo para
  pruebas y desarrollo.

## Trazabilidad

Sigue [W3C Trace Context Level 1](https://www.w3.org/TR/trace-context/), con las mismas reglas
que la librería de C++:

- Una cabecera inválida se ignora y se inicia una traza nueva; nunca se rechaza la petición. Es
  inválida, por ejemplo, con mayúsculas, con ids en ceros, con la versión `ff` o con una versión
  `00` que no mida 55 caracteres.
- La respuesta trae `traceparent` con el mismo `trace_id` y un `span_id` nuevo.
- `cabeceras_salientes()` devuelve el `traceparent` de la petición en curso, para propagarlo a
  otro servicio o a un mensaje del broker. Fuera de una petición (en un worker) empieza una traza
  nueva.

```python
from ated_chasis import cabeceras_salientes
httpx.get(f"{padron}/api/v1/productores", headers=cabeceras_salientes())
await canal.default_exchange.publish(aio_pika.Message(cuerpo, headers=cabeceras_salientes()), ...)
```

## Errores

Todo error lleva `type`, `title`, `status`, `detail`, `instance` y `trace_id`, con
`Content-Type: application/problem+json`. Los errores de validación (422) agregan `errors`, con
el mismo formato `{campo, mensaje}` que ya usan los contratos de eventos y notificaciones. Para
los errores propios del servicio:

```python
from ated_chasis.adaptador_fastapi import respuesta_problema

@app.exception_handler(EventoNoEncontrado)
async def no_encontrado(request, exc):
    return respuesta_problema(request, 404, str(exc), titulo="Evento no encontrado")
```

Una excepción no controlada responde **500** con el `trace_id`. El log registra solo su tipo
(`excepción no controlada en /ruta (RuntimeError)`) y nunca su texto, que puede traer datos de la
petición.

## Logs

- `timestamp` en UTC con milisegundos; `level` en `DEBUG`, `INFO`, `WARN` o `ERROR`.
- El `trace_id` sale de `extra={"trace_id": ...}`, de la petición en curso o, en eventos sin
  petición (como el arranque), de una traza nueva.
- El log de acceso de uvicorn se desactiva: el chasis registra cada petición con la plantilla de
  la ruta y sin la IP del cliente. El nivel es `INFO`, `WARN` (4xx) o `ERROR` (5xx).
- Salida en JSON ASCII (`"ñ"` → `"ñ"`), para que ninguna consola falle por la codificación.

## Métricas

- `route` es la plantilla (`/api/v1/eventos/{evento_id}`), nunca la URL real. Lo que no coincide
  con ninguna ruta se etiqueta `desconocida`, igual que en C++.
- Límites del histograma: los de los clientes oficiales de Prometheus, más 0.3 (el SLO de 300 ms)
  y 2 (el timeout de 2 s).
- También cuenta los 401 del JWT, con su ruta.

## Salud y apagado

`/ready` corre las `comprobaciones` en paralelo, cada una con un máximo de 2 s. Cuando uvicorn
recibe SIGTERM, el chasis marca el servicio como no disponible antes de cerrar: `/ready` pasa a
503 y el log registra `servicio detenido`.

## Pruebas y conformidad

```bash
cd chassis/libs/python
pip install -e ".[dev]"
pytest        # 116 pruebas, cobertura ≥ 80 % (hoy 99 %)
ruff check .
mypy          # --strict
```

`tests/test_conformidad.py` levanta [`ejemplo/servidor.py`](ejemplo/servidor.py) con uvicorn, en
un puerto libre, y le corre la prueba de conformidad PLT-11 con sus logs. En Linux además lo apaga
con SIGTERM y revisa los logs del apagado. Para correrla a mano:

```bash
ATED_JWT_SECRET=desarrollo PYTHONPATH=chassis/libs/python/src \
  uvicorn servidor:app --app-dir chassis/libs/python/ejemplo --port 8000
PYTHONPATH=chassis/tests/src python -m conformidad http://127.0.0.1:8000 --logs <archivo de logs>
```

El gate `Librería del chasis Python` de [`quality-gates.yml`](../../../.github/workflows/quality-gates.yml)
corre lint, pruebas y cobertura (mínimo 80 %) en cada PR que toca la librería o la prueba de
conformidad.

## Adoptarla en un servicio

Al pasar a la librería, `eventos-trazabilidad` y `notificaciones` borran su `traceparent`, sus
errores y su `/health` propios (los marcados `TODO(EVT-05)`). Hay dos detalles a resolver al
migrar:

- **Imagen Docker:** el `Dockerfile` de cada servicio se construye desde `services/<servicio>/`,
  que no ve `chassis/`. Hay que construir desde la raíz del repositorio o publicar el paquete.
- **Pruebas del servicio:** las que llaman a `/api/v1/*` necesitan un token. Se crea con
  `emitir_jwt(...)` y un `ATED_JWT_SECRET` de prueba.
