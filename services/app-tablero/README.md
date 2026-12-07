# App Tablero

Aplicación Flutter 3 (web) · Dart con el tablero de control del sistema: indicadores, padrón,
campañas y estado de los nodos de la base de datos. Consume las APIs a través del gateway.

- **Responsable:** G5 (`@ResilientOps-Team/g5-tablero`)
- **Puerto:** 8090
- **APIs:** no expone endpoints propios; consume `/api/v1/*` del gateway (puerto 8080)

Ver la arquitectura en
[docs/proyecto/02-arquitectura-y-estandares.md](../../docs/proyecto/02-arquitectura-y-estandares.md).

## Cómo ejecutar

Requiere Flutter 3.50 o superior (Dart 3.14), que es lo que pide `very_good_analysis` 11.1.

```bash
cd services/app-tablero
flutter pub get
flutter run -d chrome            # app en el navegador
flutter test --coverage          # pruebas y cobertura (coverage/lcov.info)
flutter analyze --fatal-infos    # análisis estricto (very_good_analysis, 0 issues)
dart format .                    # formato (la CI usa --set-exit-if-changed)
flutter build web --release      # build en build/web
```

La CI ([`ci-app-tablero.yml`](../../.github/workflows/ci-app-tablero.yml)) corre en cada PR que toca la
app: formato, análisis estático, pruebas con cobertura ≥ 70 %, build web y escenarios E2E en Chrome
headless. Además exige el análisis estricto: `flutter analyze --fatal-infos` falla también con los
avisos `info`. Su check es `App tablero · Resultado`.

## Modelos y repositorios

Los modelos de `lib/src/domain/` salen de los contratos que consume la app (APP-06):
`Ciudadano` y su linaje, `ReporteCalidadDatos`, `Indicadores` y `Campana`. Las interfaces de los
repositorios están en `lib/src/application/repositorios.dart` y sus implementaciones HTTP en
`lib/src/api/`, sobre el cliente de la librería del chasis
[`chassis/libs/dart`](../../chassis/libs/dart/README.md) (`traceparent`, JWT, reintentos y errores
RFC 9457).

- Los campos que la app no conoce se ignoran; si falta un campo obligatorio o tiene otro tipo,
  el repositorio lanza `ErrorApi` con el `trace_id` de la llamada, como cualquier otro fallo.
- `buscarPorDni` devuelve `null` con un 404: la pantalla muestra "Sin resultados".
- Las pruebas reemplazan el cliente HTTP con `mocktail` y usan los ejemplos de los contratos.
- Las pruebas de contrato (APP-10, `test/contratos/`) validan contra los `openapi.yaml` de los
  proveedores lo que la app envía y espera; ver
  [api/README.md](api/README.md#pruebas-de-contrato-app-10).

## Estado de la plataforma (APP-09)

La pantalla *Estado de la plataforma* (CU-07) muestra con un semáforo los servicios, los 3 nodos
de la base de datos y los 4 SLOs del módulo 7, según Prometheus. Se actualiza sola cada 15 s,
el intervalo con que Prometheus consulta a cada servicio.

| Sección | Verde | Ámbar | Rojo |
|---------|-------|-------|------|
| Servicio o nodo | `up == 1` | — | `up == 0` (no responde) |
| Base de datos (réplicas) | 3 de 3 nodos | Cae uno: sigue con quórum (2 de 3) | Sin quórum |
| SLO con presupuesto de error | Burn rate de 1 h ≤ 1 | Burn rate > 1 | Burn rate > 14,4 o alerta del SLO disparada |

Al apagar `nodo-centro` (la simulación de incidente de G1), la base de datos pasa a ámbar, el
nodo a rojo y los servicios siguen en verde. Un SLO sin tráfico o sin métricas (el de mensajes de
campaña, que espera las métricas de G4) se muestra como *Sin datos*.

La app no consulta Prometheus con PromQL libre. Su nginx ([`nginx/default.conf`](nginx/default.conf))
expone dos rutas de solo lectura, a las que se llega por el gateway como al resto de la app:

| Ruta | Consulta fija a Prometheus |
|------|----------------------------|
| `GET /plataforma/objetivos` | `up` |
| `GET /plataforma/slos` | `{__name__=~"ated:gateway_burn_rate:1h\|ated:api_burn_rate:1h\|ALERTS"}` |

nginx ignora la consulta y el cuerpo que mande el navegador, acepta solo `GET`, no reenvía el JWT
ni las cookies y resuelve `prometheus` en cada petición: si la app corre sin el compose, nginx
arranca igual y esas rutas responden 502 (la pantalla muestra el error y permite reintentar).

## Panel de SLOs (APP-19)

Desde *Estado de la plataforma*, el botón **Ver el detalle de los SLOs** abre el panel de los 4
SLOs del módulo 7, que también se actualiza solo cada 15 s. Cada SLO muestra su semáforo (el mismo
de APP-09), su objetivo, lo que mide Prometheus y sus alertas:

| SLO | Medición | Burn rate |
|-----|----------|-----------|
| Disponibilidad del gateway ≥ 99 % | Respuestas sin error 5xx en la última hora | 5 min, 30 min, 1 h y 6 h |
| p95 de `/api/v1/*` ≤ 300 ms | Peticiones en ≤ 300 ms en la última hora (meta 95 %) | 5 min, 30 min, 1 h y 6 h |
| 0 errores 5xx con un nodo caído | Nodos de la base de datos caídos; rojo si se dispara `Errores5xxConNodoCaido` | — |
| 99 % de mensajes de campaña en < 60 s | *Sin datos* hasta que el worker de notificaciones (G4) publique sus métricas | — |

Las ventanas son las de las alertas de `deploy/observability/prometheus/reglas/slo.yml`: la rápida
mira 1 h y 5 min (> 14,4) y la lenta, 6 h y 30 min (> 6). Al final, el panel lista todas las
alertas de Prometheus, primero las disparadas y después las pendientes, con su severidad y el
nodo o componente afectado.

El panel lee `GET /plataforma/objetivos` (para los nodos) y `GET /plataforma/slos/detalle`, otra
consulta fija del nginx de la app:
`{__name__=~"ated:(gateway_disponibilidad:ratio_rate1h|gateway_burn_rate:(5m|30m|1h|6h)|api_lentas:ratio_rate1h|api_burn_rate:(5m|30m|1h|6h))|ALERTS"}`.

## Pruebas E2E con Gherkin (APP-11)

Los casos de uso del tablero se describen en Gherkin, en español, en
[`integration_test/features/`](integration_test/features/), y se ejecutan con `integration_test` en
Chrome headless:

| Característica | Prueba | Escenarios |
|----------------|--------|------------|
| [CU-02 · Padrón](integration_test/features/cu02_padron.feature) | [`cu02_padron_test.dart`](integration_test/cu02_padron_test.dart) | Persona encontrada con su linaje, sin resultados, DNI inválido, padrón caído (el resto sigue operativo) y sesión vencida |

- Cada escenario del `.feature` es un `escenario('…')` con el mismo título y sus pasos como
  comentarios. [`test/bdd/escenarios_test.dart`](test/bdd/escenarios_test.dart) corre con
  `flutter test` y falla si un escenario no tiene prueba o una prueba no tiene escenario.
- La app corre completa (pantallas, estado, repositorios HTTP y el cliente del chasis con JWT,
  `traceparent` y reintentos) contra un gateway simulado
  ([`integration_test/soporte/`](integration_test/soporte/)) que responde como el emisor de tokens
  y el padrón, según sus contratos. Solo la red es falsa; la suite contra el compose completo es la
  de G1 en [`e2e/`](../../e2e/).
- El escenario de la búsqueda mide el indicador de carga y el tiempo hasta ver los datos
  (RNF-APP-06: ≤ 1 s); los tiempos quedan en el resumen del job y en el artefacto `e2e-web-tablero`.
- CU-06 (campañas) se agrega cuando su pantalla llegue a `main`.

Para correrlas en local hace falta Chrome y un [ChromeDriver](https://googlechromelabs.github.io/chrome-for-testing/)
de la misma versión:

```bash
chromedriver --port=4444 &
flutter drive --driver=test_driver/integration_test.dart \
  --target=integration_test/cu02_padron_test.dart -d web-server --browser-name=chrome
# Con --no-headless se ve el navegador.
```

La CI las corre en el job `E2E web (integration_test, Chrome headless)` de
[`ci-app-tablero.yml`](../../.github/workflows/ci-app-tablero.yml), que forma parte de
`App tablero · Resultado`.

## Imagen Docker

El [`Dockerfile`](Dockerfile) compila la app con Flutter 3.50.2 (descargado del archivo oficial y
verificado con su SHA-256) y la sirve con `nginx-unprivileged` (usuario 101) en el puerto 8090.
nginx responde `GET /health` con el JSON del estándar del chasis y escribe un log JSON por
petición con el `trace_id` del `traceparent`.

La imagen se construye desde la raíz del repositorio, porque la app usa `chassis/libs/dart`.
[`Dockerfile.dockerignore`](Dockerfile.dockerignore) deja entrar solo la app y esa librería.

```bash
docker build -f services/app-tablero/Dockerfile -t ated/app-tablero .
docker run --rm -p 8090:8090 ated/app-tablero    # curl localhost:8090/health

cd deploy && docker compose up -d --build app-tablero   # con el resto: http://localhost:8080/
```

La CI ([`imagen-app-tablero.yml`](../../.github/workflows/imagen-app-tablero.yml)) construye la
imagen en cada PR que toca la app o la librería del chasis y verifica usuario no root,
`HEALTHCHECK`, estado `healthy` y tamaño máximo de 120 MB; en `main` la publica en GHCR.

## Estructura

```
app-tablero/
├── lib/
│   ├── main.dart            # Punto de entrada
│   └── src/
│       ├── domain/          # Modelos y reglas; sin Flutter ni otras capas
│       ├── application/     # Estado y casos de uso; no conoce api ni presentation
│       ├── api/             # Clientes HTTP del gateway; no conoce presentation
│       └── presentation/    # Widgets y pantallas
├── test/                    # Pruebas (espejo de lib/), reglas entre capas y trazabilidad BDD
├── integration_test/        # E2E en Chrome: features/*.feature (Gherkin) y sus pruebas (APP-11)
├── test_driver/             # Lado de flutter drive de las pruebas E2E
├── web/                     # index.html y manifest.json de Flutter web
├── nginx/default.conf       # nginx de la imagen: /health, logs JSON, gzip y caché
├── rendimiento/             # Medición de carga, descarga y Lighthouse (APP-18, Node)
├── docs/rendimiento/        # Evidencia de APP-18: último reporte de Lighthouse y resultados
├── Dockerfile               # Flutter 3.50.2 → nginx sin root en :8090 (APP-12)
├── Dockerfile.dockerignore  # Contexto: la raíz del repo, solo la app y chassis/libs/dart
├── api/                     # Contratos que consume (referencia)
├── config/                  # Configuración externalizada (URL del gateway, etc.)
├── pubspec.yaml             # name: app_tablero (lo usa release-please)
└── analysis_options.yaml    # very_good_analysis 11.1.0 (APP-14)
```

## Calidad

Requisitos de calidad de la app (APP-01): [g5-app-tablero.md](../../docs/criterios-calidad-costos/requisitos-servicios/g5-app-tablero.md).

| Umbral | Valor |
|--------|-------|
| Cobertura de pruebas | ≥ 70 % (≥ 80 % en `chassis/libs/dart`) |
| Análisis estático | 0 issues de `flutter analyze --fatal-infos` con `very_good_analysis` 11.1.0 |
| Tiempo de carga inicial | < 3 s hasta el primer frame (mediana de 5 corridas) |
| Descarga inicial | ≤ 5 MB transferidos con la caché vacía |
| Accesibilidad | Lighthouse *Accessibility* ≥ 90 |
| Dependencias | 0 vulnerabilidades conocidas en los `pubspec.lock` (OSV-Scanner) |

La auditoría de dependencias (APP-17) corre en la CI de la app y cada lunes: OSV-Scanner revisa el
`pubspec.lock` de la app y el de `chassis/libs/dart`, y el resumen del job muestra
`flutter pub outdated`. Dependabot propone cada semana las actualizaciones de `pub` y de las
imágenes base del `Dockerfile`.

## Rendimiento (APP-18)

[`rendimiento/medir.mjs`](rendimiento/medir.mjs) abre la app 5 veces en Chrome headless con la
caché vacía y la red del perfil *desktop* de Lighthouse. En cada corrida mide el tiempo hasta el
evento `flutter-first-frame` y los bytes transferidos. Después pasa Lighthouse (*Performance* y
*Accessibility*). Sale con error si una mediana o la accesibilidad no cumplen su umbral.

```bash
cd deploy && docker compose up -d --build app-tablero   # o docker run … -p 8090:8090
cd ../services/app-tablero/rendimiento
npm ci --ignore-scripts      # usa el Chrome instalado (CHROME_PATH si no lo encuentra)
npm test                     # pruebas de la evaluación
npm run medir                # escribe los reportes en ../docs/rendimiento/
```

En la CI lo ejecuta el job `rendimiento` de `ci-app-tablero.yml` sobre la imagen recién
construida y guarda el reporte como artefacto `rendimiento-app-tablero`. La evidencia y la línea
base están en [`docs/rendimiento/`](docs/rendimiento/README.md).

## Widget tests por estado (APP-07)

Cada pantalla tiene un widget test por estado, con datos de ejemplo de los contratos. El nombre
de la prueba empieza con el estado (`cargando: …`, `vacío: …`, `error: …`, `datos: …`):

| Pantalla | Prueba | cargando | vacío | error | datos |
|----------|--------|:--------:|:-----:|:-----:|:-----:|
| Inicio de sesión | [`pantalla_inicio_sesion_test.dart`](test/src/presentation/pantallas/pantalla_inicio_sesion_test.dart) | ✅ | ✅ | ✅ | ✅ |
| Inicio (módulos) | [`pantalla_inicio_test.dart`](test/src/presentation/pantallas/pantalla_inicio_test.dart) | — | ✅ | — | ✅ |
| Padrón (CU-02) | [`pantalla_padron_test.dart`](test/src/presentation/pantallas/pantalla_padron_test.dart) | ✅ | ✅ | ✅ | ✅ |
| Calidad de datos (CU-03) | [`pantalla_calidad_datos_test.dart`](test/src/presentation/pantallas/pantalla_calidad_datos_test.dart) | ✅ | ✅ | ✅ | ✅ |
| Indicadores (CU-05) | [`pantalla_indicadores_test.dart`](test/src/presentation/pantallas/pantalla_indicadores_test.dart) | ✅ | ✅ | ✅ | ✅ |
| Campañas (CU-06) | [`pantalla_campanas_test.dart`](test/src/presentation/pantallas/pantalla_campanas_test.dart) | ✅ | ✅ | ✅ | ✅ |
| Estado de la plataforma (CU-07) | [`pantalla_plataforma_test.dart`](test/src/presentation/pantallas/pantalla_plataforma_test.dart) | ✅ | ✅ | ✅ | ✅ |
| Panel de SLOs (CU-07) | [`pantalla_slos_test.dart`](test/src/presentation/pantallas/pantalla_slos_test.dart) | ✅ | ✅ | ✅ | ✅ |

- La pantalla de inicio no llama al gateway, así que no tiene `cargando` ni `error`; su estado
  `vacío` es sin sesión.
- En Campañas, `error` cubre la creación rechazada (no se reintenta) y una consulta del avance
  que falla: el error se muestra y el seguimiento continúa.
- [`test/arquitectura/estados_pantallas_test.dart`](test/arquitectura/estados_pantallas_test.dart)
  falla si una pantalla de `lib/src/presentation/pantallas/` no declara sus estados o si le
  falta la prueba de alguno. Una pantalla nueva tiene que agregarse ahí.
- Todas las pantallas prueban además las guías de accesibilidad de Flutter (tamaño de los
  objetivos táctiles con etiqueta y contraste del texto).

Creado desde `service-template`. El código, el `pubspec.yaml` y el `Dockerfile` los agrega G5.
