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
app: formato, análisis estático, pruebas con cobertura ≥ 70 % y build web. Su check es
`App tablero · Resultado`.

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

Creado desde `service-template`. El código, el `pubspec.yaml` y el `Dockerfile` los agrega G5.
