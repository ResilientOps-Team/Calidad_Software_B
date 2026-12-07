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
app: formato, análisis estático, pruebas con cobertura ≥ 70 % y build web. Además exige el análisis
estricto: `flutter analyze --fatal-infos` falla también con los avisos `info`. Su check es
`App tablero · Resultado`.

## Imagen Docker

El [`Dockerfile`](Dockerfile) compila la app con Flutter 3.50.2 (descargado del archivo oficial y
verificado con su SHA-256) y la sirve con `nginx-unprivileged` (usuario 101) en el puerto 8090.
nginx responde `GET /health` con el JSON del estándar del chasis y escribe un log JSON por
petición con el `trace_id` del `traceparent`.

```bash
docker build -t ated/app-tablero services/app-tablero
docker run --rm -p 8090:8090 ated/app-tablero    # curl localhost:8090/health

cd deploy && docker compose up -d --build app-tablero   # con el resto: http://localhost:8080/
```

La CI ([`imagen-app-tablero.yml`](../../.github/workflows/imagen-app-tablero.yml)) construye la
imagen en cada PR que toca la app y verifica usuario no root, `HEALTHCHECK`, estado `healthy` y
tamaño máximo de 120 MB; en `main` la publica en GHCR.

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
├── test/                    # Pruebas (espejo de lib/) y reglas entre capas
├── web/                     # index.html y manifest.json de Flutter web
├── nginx/default.conf       # nginx de la imagen: /health, logs JSON, gzip y caché
├── Dockerfile               # Flutter 3.50.2 → nginx sin root en :8090 (APP-12)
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
| Tiempo de carga inicial | < 3 s hasta el primer frame |
| Dependencias | 0 vulnerabilidades conocidas en los `pubspec.lock` (OSV-Scanner) |

La auditoría de dependencias (APP-17) corre en la CI de la app y cada lunes: OSV-Scanner revisa el
`pubspec.lock` de la app y el de `chassis/libs/dart`, y el resumen del job muestra
`flutter pub outdated`. Dependabot propone cada semana las actualizaciones de `pub` y de las
imágenes base del `Dockerfile`.

Creado desde `service-template`. El código, el `pubspec.yaml` y el `Dockerfile` los agrega G5.
