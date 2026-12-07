# deploy · ATED-Perú con una sola orden

`docker-compose.yml` levanta todo el sistema: la base de datos distribuida de 3 nodos, el
broker, el SMTP de pruebas, el gateway y los 5 componentes (PLT-13, issue #24).

## Requisitos

- Docker Desktop (Windows/macOS) o Docker Engine con el plugin `docker compose` v2.
- Unos 4 GB de RAM libres para Docker (cada nodo de CockroachDB usa ~512 MB).

## Uso

```bash
cd deploy
docker compose up -d          # levanta todo
docker compose ps             # estado y healthchecks
./scripts/verificar-salud.sh  # comprueba que todo responda 200
docker compose logs -f gateway
docker compose down           # apaga (los datos quedan en volúmenes)
docker compose down -v        # apaga y borra los datos
```

`db-init` inicializa el cluster, ejecuta `database/init/*.sql` y termina con
`bases, usuarios y replicación listos`; es normal que aparezca como `exited (0)`.

Para cambiar valores locales (usuario de RabbitMQ, número de workers), copia `.env.example` a
`.env`. `.env` nunca se versiona.

**Windows: `Ports are not available ... 26257`.** Hyper-V reserva rangos de puertos al
arrancar (`netsh int ipv4 show excludedportrange protocol=tcp`) y a veces incluye el 26257.
Pon otro puerto en `deploy/.env`, por ejemplo `ATED_SQL_PORT=36257`. Solo cambia el puerto de
tu máquina: dentro de Docker los servicios siguen usando `haproxy:26257`.

## Qué levanta

| Servicio | Puerto en tu máquina | Para qué |
|----------|----------------------|----------|
| `gateway` (Traefik) | 8080 | Único punto de entrada HTTP. `/ping` responde si está vivo |
| `emisor-tokens` | — (interno) | Emite JWT de desarrollo y los valida para el gateway |
| `nodo-norte`, `nodo-centro`, `nodo-sur` | — | CockroachDB, 3 réplicas de cada dato |
| `haproxy` | 26257 (SQL, `ATED_SQL_PORT`), 8088 (consola), 8404 (estado) | Balancea entre los nodos vivos |
| `rabbitmq` | 5672 (AMQP), 15672 (consola, usuario `ated` / `ated-dev`) | Broker de mensajes |
| `mailpit` | 1025 (SMTP), 8025 (bandeja web) | Correo de pruebas |
| `padron-ciudadano` | 8081 | G2 |
| `motor-coincidencias` | 8082 | G3 |
| `eventos-trazabilidad` | 8083 | G4 |
| `notificaciones` + `notificaciones-worker` | 8084 | G4 |
| `app-tablero` | 8090 | G5 |
| `prometheus` | 9090 | Métricas, SLOs y alertas de burn rate |
| `grafana` | 3000 | Tableros (sin login; admin / `ated-dev` para editar) |
| `loki` + `promtail` | 3100 | Logs de todos los contenedores; búsqueda por `trace_id` |

Los servicios se encuentran entre sí por nombre (`http://motor-coincidencias:8082`,
`haproxy:26257`, `rabbitmq:5672`, `mailpit:1025`) y reciben su configuración solo por
variables `ATED_*`.

## Componentes y perfiles

Cada componente se construye desde `services/<componente>/Dockerfile`. Mientras ese Dockerfile
no exista, el servicio queda detrás de un **perfil** para que `docker compose up` no falle:

| Componente | Perfil | Probarlo antes de quitar el perfil |
|------------|--------|-------------------------------------|
| `padron-ciudadano` | — (tiene Dockerfile) | `docker compose up -d --build padron-ciudadano` |
| `motor-coincidencias` | — (tiene Dockerfile desde MOT-11) | `docker compose up -d --build motor-coincidencias` |
| `eventos-trazabilidad` | `eventos` | `docker compose --profile eventos up -d --build` |
| `notificaciones` + worker | `notificaciones` | `docker compose --profile notificaciones up -d --build` |
| `app-tablero` | — (tiene Dockerfile desde APP-12) | `docker compose up -d --build app-tablero` |

**Cuando tu grupo agregue su Dockerfile**, borra la línea `profiles:` de tu servicio en
`docker-compose.yml` en el mismo PR. Desde ese momento entra en `docker compose up`.

El Dockerfile de cada servicio debe exponer su puerto, tener `HEALTHCHECK` contra `/health` y
correr con usuario no root (estándar *Contenedores* de la sección 2.3).
Parte de la plantilla de tu stack en
[chassis/build-logic/docker/](../chassis/build-logic/docker/README.md), que ya cumple esas reglas.

## Gateway y autenticación

Todo entra por http://localhost:8080. Las rutas están en
[`gateway/dynamic/rutas.yml`](gateway/dynamic/rutas.yml) y Traefik las recarga al guardar:

| Ruta | Va a | Token |
|------|------|:-----:|
| `/api/v1/importaciones`, `/ciudadanos`, `/productores`, `/calidad-datos` | `padron-ciudadano` | Sí |
| `/api/v1/eventos`, `/api/v1/indicadores` | `eventos-trazabilidad` | Sí |
| `/api/v1/campanas` | `notificaciones` | Sí |
| Cualquier otra `/api/...` | 404 | Sí |
| `POST /auth/token` | `emisor-tokens` | No |
| `/ping` | el propio gateway | No |
| `/` (resto) | `app-tablero` | No |

`motor-coincidencias` es interno y no se publica. Sin token, una API responde **401** en
formato RFC 9457. Con token válido, el servicio recibe las cabeceras `X-Ated-Usuario` y
`X-Ated-Rol`.

**Pedir un token de desarrollo** (roles: `operador`, `funcionario`, `autoridad`):

```bash
TOKEN=$(curl -s -X POST localhost:8080/auth/token -H 'Content-Type: application/json' \
  -d '{"usuario": "ana", "rol": "funcionario"}' | sed -n 's/.*"access_token": *"\([^"]*\)".*/\1/p')
curl -H "Authorization: Bearer $TOKEN" localhost:8080/api/v1/indicadores
```

El emisor es **solo para desarrollo**: firma con `ATED_JWT_SECRET` (HS256) y no tiene
contraseñas. Para comprobar que todas las APIs exigen token:

```bash
./scripts/probar-gateway.sh
```

## Base de datos

- Los servicios se conectan a `haproxy:26257`, nunca a un nodo concreto.
- HAProxy solo envía tráfico a los nodos cuyo `/health?ready=1` responde 200.
- Modo `--insecure` (sin TLS): solo para desarrollo local y la demo.
- HAProxy reintenta en otro nodo si el elegido acaba de caer (`retries` + `redispatch`).

### Bases, usuarios y replicación

`db-init` ejecuta en orden los scripts de [`database/init/`](database/init/). Son idempotentes,
así que se pueden volver a correr sin problema:

| Script | Qué crea |
|--------|----------|
| `01-bases-y-usuarios.sql` | Bases `padron`, `eventos`, `notificaciones` y un usuario con el mismo nombre, dueño de su base |
| `02-replicacion.sql` | Factor de replicación 3 (cada dato en los 3 nodos) |
| `03-plataforma.sql` | Base `plataforma` con la tabla `latidos`, usada para probar lecturas y escrituras |
| `04-apagado-ordenado.sql` | Un nodo que se apaga avisa "no listo" 8 s antes de rechazar conexiones (PLT-28) |

Cada servicio recibe `ATED_DB_HOST=haproxy`, `ATED_DB_PORT=26257`, `ATED_DB_NAME` y
`ATED_DB_USER`. Por ejemplo, la URL JDBC de padrón es
`jdbc:postgresql://haproxy:26257/padron?user=padron&sslmode=disable`.

Para entrar a la consola SQL:

```bash
docker exec -it nodo-norte cockroach sql --insecure --host=haproxy:26257
```

Para agregar una tabla compartida o un ajuste del cluster, crea un script nuevo con el siguiente
número (`04-...sql`). Las tablas de cada servicio las crean sus propias migraciones.

### Ensayo: caída de `nodo-centro`

```bash
./scripts/probar-caida-nodo.sh            # apaga nodo-centro, prueba SELECT e INSERT y lo enciende
./scripts/probar-caida-nodo.sh nodo-sur   # lo mismo con otro nodo
```

El script hace un `INSERT` y un `SELECT` por HAProxy antes de apagar el nodo y otra vez con el
nodo caído, y comprueba que la fila nueva se lea. Termina con
`SELECT e INSERT siguieron funcionando con nodo-centro caído.` y vuelve a encender el nodo.

Justo después de la caída, CockroachDB tarda unos segundos en pasar a otro nodo los *leases*
(el nodo que coordina cada rango de datos) que tenía el nodo caído. Una escritura en ese momento
puede devolver un error **reintentable** (`SQLSTATE 40001` o `40003`, "result is ambiguous").
Por eso el script reintenta cada operación hasta 30 s e indica cuántos intentos tomó (por
ejemplo `INSERT (3 intentos, 6 s)`). **Los servicios deben hacer lo mismo**: reintentar las
transacciones ante esos códigos, como recomienda CockroachDB. Además, los nodos tienen
`stop_grace_period: 60s` para que `docker stop` les deje ceder sus leases antes de apagarse.

En http://localhost:8404 se ve qué nodos están arriba y en http://localhost:8088 la consola de
CockroachDB.

### Simulación del incidente completo (PLT-28)

```bash
docker compose --profile eventos --profile notificaciones up -d
./scripts/simular-incidente.sh
```

Con carga de k6, apaga `nodo-centro` y un worker de notificaciones, y mide los SLOs, las
alertas y la recuperación (≈ 5 minutos). Deja el registro en `simulacion/reportes/`. Qué hacer
en un incidente real: [runbook de caída de un nodo](../docs/runbooks/caida-nodo-bd.md).

## Pendiente en otras tareas

| Tarea | Qué agrega aquí |
|-------|-----------------|
| PLT-15 (#26) | Rutas `/api/v1/*` y validación de JWT en `gateway/dynamic/` |
| PLT-16 (#27) | Arnés E2E en `../e2e/` que usa este compose |
