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

La primera vez, `db-init` inicializa el cluster y termina con `cluster inicializado`; es normal
que aparezca como `exited (0)`.

Para cambiar valores locales (usuario de RabbitMQ, número de workers), copia `.env.example` a
`.env`. `.env` nunca se versiona.

## Qué levanta

| Servicio | Puerto en tu máquina | Para qué |
|----------|----------------------|----------|
| `gateway` (Traefik) | 8080 | Único punto de entrada HTTP. `/ping` responde si está vivo |
| `nodo-norte`, `nodo-centro`, `nodo-sur` | — | CockroachDB, 3 réplicas de cada dato |
| `haproxy` | 26257 (SQL), 8088 (consola), 8404 (estado) | Balancea entre los nodos vivos |
| `rabbitmq` | 5672 (AMQP), 15672 (consola, usuario `ated` / `ated-dev`) | Broker de mensajes |
| `mailpit` | 1025 (SMTP), 8025 (bandeja web) | Correo de pruebas |
| `padron-ciudadano` | 8081 | G2 |
| `motor-coincidencias` | 8082 | G3 |
| `eventos-trazabilidad` | 8083 | G4 |
| `notificaciones` + `notificaciones-worker` | 8084 | G4 |
| `app-tablero` | 8090 | G5 |

Los servicios se encuentran entre sí por nombre (`http://motor-coincidencias:8082`,
`haproxy:26257`, `rabbitmq:5672`, `mailpit:1025`) y reciben su configuración solo por
variables `ATED_*`.

## Componentes y perfiles

Cada componente se construye desde `services/<componente>/Dockerfile`. Mientras ese Dockerfile
no exista, el servicio queda detrás de un **perfil** para que `docker compose up` no falle:

| Componente | Perfil | Probarlo antes de quitar el perfil |
|------------|--------|-------------------------------------|
| `padron-ciudadano` | `padron` | `docker compose --profile padron up -d --build` |
| `motor-coincidencias` | `motor` | `docker compose --profile motor up -d --build` |
| `eventos-trazabilidad` | `eventos` | `docker compose --profile eventos up -d --build` |
| `notificaciones` + worker | `notificaciones` | `docker compose --profile notificaciones up -d --build` |
| `app-tablero` | `tablero` | `docker compose --profile tablero up -d --build` |

**Cuando tu grupo agregue su Dockerfile**, borra la línea `profiles:` de tu servicio en
`docker-compose.yml` en el mismo PR. Desde ese momento entra en `docker compose up`.

El Dockerfile de cada servicio debe exponer su puerto, tener `HEALTHCHECK` contra `/health` y
correr con usuario no root (estándar *Contenedores* de la sección 2.3).
Parte de la plantilla de tu stack en
[chassis/build-logic/docker/](../chassis/build-logic/docker/README.md), que ya cumple esas reglas.

## Base de datos

- Los servicios se conectan a `haproxy:26257`, nunca a un nodo concreto.
- HAProxy solo envía tráfico a los nodos cuyo `/health?ready=1` responde 200.
- Modo `--insecure` (sin TLS): solo para desarrollo local y la demo.
- Las bases lógicas (`padron`, `eventos`, `notificaciones`), los usuarios y el factor de
  replicación 3 los crea el script de PLT-14 (#25).

### Ensayo: caída de `nodo-centro`

```bash
docker stop nodo-centro
./scripts/verificar-salud.sh      # el cluster sigue respondiendo con 2 de 3 nodos
docker start nodo-centro
```

En http://localhost:8404 se ve qué nodos están arriba y en http://localhost:8088 la consola de
CockroachDB.

## Pendiente en otras tareas

| Tarea | Qué agrega aquí |
|-------|-----------------|
| PLT-14 (#25) | Script de inicialización de BD en `database/` |
| PLT-15 (#26) | Rutas `/api/v1/*` y validación de JWT en `gateway/dynamic/` |
| PLT-16 (#27) | Arnés E2E en `../e2e/` que usa este compose |
| PLT-26 (#37) | Prometheus y Grafana en `observability/` |
