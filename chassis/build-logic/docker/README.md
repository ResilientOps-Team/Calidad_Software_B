# Imágenes Docker base por stack (PLT-20)

Una plantilla de Dockerfile **multi-etapa** por stack que ya cumple el estándar *Contenedores*
del chasis (sección 2.3 de
[02-arquitectura-y-estandares.md](../../../docs/proyecto/02-arquitectura-y-estandares.md)):

- **Multi-etapa:** la imagen final no lleva compiladores ni herramientas de build.
- **Usuario no root:** uid `10001` (`101` en nginx).
- **`HEALTHCHECK`** contra `GET /health` en `ATED_PORT`.
- **Imagen base fijada por versión** (nada de `latest`).

Y un workflow reutilizable que construye la imagen, **verifica** esas reglas y la **publica en
GHCR** con tags por versión.

| Stack | Plantilla | Build | Runtime | Lo que espera del servicio |
|-------|-----------|-------|---------|----------------------------|
| Python / FastAPI | [`python.Dockerfile`](python.Dockerfile) | `python:3.12-slim-trixie` + `pip install .` | `python:3.12.7-slim` | `pyproject.toml` instalable y app ASGI en `main:app` (o `ATED_APP`) |
| Java / Spring Boot | [`java.Dockerfile`](java.Dockerfile) | `maven:3.9.9-eclipse-temurin-21` | `eclipse-temurin:21-jre-alpine` | `mvn package` genera un jar ejecutable; escucha en `ATED_PORT` |
| C++ / CMake | [`cpp.Dockerfile`](cpp.Dockerfile) | `debian:13-slim` + g++ y CMake | `debian:12.8-slim` | Target ejecutable `BINARY`; escucha en `ATED_PORT` |
| Flutter web | [`flutter.Dockerfile`](flutter.Dockerfile) | `ghcr.io/cirruslabs/flutter:3.24.5` | `nginxinc/nginx-unprivileged:stable-alpine` | `flutter build web`; nginx responde `/health` |

Las etapas finales de las cuatro plantillas aplican las actualizaciones de seguridad del sistema
(`apt-get upgrade` o `apk upgrade`) al construir, para que el escaneo de Trivy no dependa de cuándo
se reconstruya la imagen oficial. El costo: dos builds del mismo commit pueden traer versiones
distintas de los paquetes del sistema.

## Cómo usarlo en tu servicio

### 1. Copia la plantilla como Dockerfile del servicio

```bash
cp chassis/build-logic/docker/python.Dockerfile services/eventos-trazabilidad/Dockerfile
```

Cambia el valor por defecto de `ARG PORT=` por el puerto de tu servicio (sección 2.6:
padrón 8081, motor 8082, eventos 8083, notificaciones 8084, tablero 8090). En C++ cambia también
`ARG BINARY=` por el nombre de tu target, y en Flutter `ARG SERVICE=`. `deploy/docker-compose.yml`
no pasa argumentos de build, por eso los valores por defecto deben ser los tuyos.

Pruébalo en local:

```bash
docker build -t prueba services/eventos-trazabilidad
docker run --rm -p 8083:8083 prueba     # en otra terminal: curl localhost:8083/health
```

### 2. Súmalo al compose

En el mismo PR, borra la línea `profiles:` de tu servicio en `deploy/docker-compose.yml`. Desde
ahí `docker compose up` lo levanta con el resto (ver [deploy/README.md](../../../deploy/README.md)).

### 3. Publica la imagen en GHCR

Crea `.github/workflows/imagen-<servicio>.yml` (menos de 20 líneas de YAML):

```yaml
name: Imagen · eventos-trazabilidad
on:
  pull_request:
    paths: [services/eventos-trazabilidad/**, .github/workflows/imagen-eventos-trazabilidad.yml]
  push:
    branches: [main]
    paths: [services/eventos-trazabilidad/**]
    tags: ["eventos-trazabilidad-v*"]
permissions:
  contents: write   # solo para adjuntar el SBOM al release (tags); en PR y main basta read
  packages: write
jobs:
  imagen:
    uses: ./.github/workflows/reutilizable-docker.yml
    with:
      working-directory: services/eventos-trazabilidad
      image-name: eventos-trazabilidad
      push: ${{ github.event_name == 'push' }}
```

- En un **PR** solo construye y verifica (no publica).
- En un **push a `main`** publica `ghcr.io/resilientops-team/<servicio>:main` y `:sha-<commit>`.
- Cuando **release-please** crea el tag `<servicio>-vX.Y.Z` (PLT-21), publica `:X.Y.Z` y `:X.Y`.

La primera publicación crea el paquete en la organización como privado; un owner de
`ResilientOps-Team` puede hacerlo público desde *Packages → Package settings*.

## Qué verifica el workflow

[`reutilizable-docker.yml`](../../../.github/workflows/reutilizable-docker.yml) falla si:

1. La imagen corre como root (`USER` vacío, `0` o `root`).
2. La imagen no define `HEALTHCHECK`.
3. El contenedor no llega a `healthy` en `health-timeout` segundos (se muestran sus logs).
4. Con `max-size-mb` mayor que 0, la imagen ocupa más de esos MB.

El resumen del job muestra el usuario, el `HEALTHCHECK`, el tamaño de la imagen y los tags
publicados.

### Escaneo de vulnerabilidades y SBOM (PLT-24)

Con `scan: true` (el valor por defecto) el workflow, además:

1. **Escanea la imagen con Trivy** y lista las vulnerabilidades `CRITICAL` y `HIGH` que ya tienen
   corrección disponible. Con `scan-bloquea: false` (por defecto) solo informa; con `true`,
   el job falla si encuentra alguna.
2. **Genera el SBOM con Syft** en formato SPDX JSON (`sbom-<image-name>.spdx.json`) y lo sube
   como artefacto del job.
3. **Adjunta el SBOM al GitHub Release** cuando el workflow corre por un tag
   (`<servicio>-vX.Y.Z`). El workflow que llama debe conceder `contents: write`.

`scan-bloquea` queda en `false` por defecto: cada servicio decide cuándo activarlo. En la autoprueba
de las plantillas ya está en `true` para Python, Java y C++, que tras actualizar las bases quedaron
con 0 vulnerabilidades críticas y altas con corrección. Flutter sigue en informe: `nginx 1.30.6`
tiene 6 avisos corregidos en `1.30.7` que la imagen `nginx-unprivileged` aún no incluye
([#178](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/178)). Cuando la
reconstruyan, también pasa a `true`.

Las acciones `aquasecurity/trivy-action` y `anchore/sbom-action` van fijadas por commit y no
por tag, porque en marzo de 2026 se comprometieron tags de `trivy-action`
([GHSA-69fq-xp46-6x23](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23)).

## Parámetros

| Parámetro | Por defecto | Para qué |
|-----------|-------------|----------|
| `working-directory` | (obligatorio) | Carpeta del servicio; es el contexto de build |
| `image-name` | (obligatorio) | Nombre en GHCR; usa el del componente para que coincida con los tags de release |
| `dockerfile` | `Dockerfile` | Ruta del Dockerfile relativa a `working-directory` |
| `build-args` | — | Argumentos de build, uno por línea (`PORT=8083`) |
| `push` | `false` | Publica en GHCR; el workflow que llama debe dar `packages: write` |
| `verify-health` | `true` | Arranca el contenedor y espera `healthy`; desactívalo solo si `/health` necesita la BD |
| `health-timeout` | `120` | Segundos máximos de espera |
| `scan` | `true` | Escanea con Trivy y genera el SBOM con Syft |
| `scan-bloquea` | `false` | Falla el job si Trivy encuentra vulnerabilidades `CRITICAL` o `HIGH` con corrección; con `false` solo informa |
| `max-size-mb` | `0` | Falla el job si la imagen ocupa más de estos MB (10^6 bytes, como `docker images`); `0` = sin límite |

## Autoprueba

[`ci-imagenes-plataforma.yml`](../../../.github/workflows/ci-imagenes-plataforma.yml) construye
las cuatro plantillas contra los servicios mínimos de [`ejemplos/`](ejemplos/) (cada uno solo
responde `/health`) cada vez que cambian las plantillas o el workflow. Si modificas una
plantilla, ese job debe quedar en verde antes del merge.
