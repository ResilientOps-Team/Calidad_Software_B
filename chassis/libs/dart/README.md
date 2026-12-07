# Librería del chasis en Dart (`ated_chasis`)

Implementa para la [app tablero](../../../services/app-tablero/README.md) (Flutter web) los
estándares de [`chassis/cross-cutting/`](../../cross-cutting/) que aplican a un cliente:
**`traceparent` W3C**, **errores RFC 9457**, **timeout y reintentos**, **JWT** y **logs JSON**
(APP-05).

Es Dart puro (sin `dart:io` ni Flutter): funciona en el navegador y se prueba sin él. Solo depende
de [`http`](https://pub.dev/packages/http).

## Uso

```yaml
# services/app-tablero/pubspec.yaml
dependencies:
  ated_chasis:
    path: ../../chassis/libs/dart
```

```dart
import 'package:ated_chasis/ated_chasis.dart';

final registro = RegistroJson(
  const IdentidadServicio(servicio: 'app-tablero', version: '0.1.0'),
);

final api = ClienteAted(
  base: Uri.base, // la app y las APIs comparten origen en el gateway
  registro: registro,
  token: () => sesion.jwt, // null si no hay sesión
  alNoAutorizado: () => irAlInicioDeSesion(),
);

try {
  final respuesta = await api.get('/api/v1/indicadores');
  final indicadores = respuesta.objeto; // Map<String, Object?>
} on ErrorApi catch (error) {
  // error.problema.title, .detail y .traceId, listos para mostrar
}
```

## Qué hace cada llamada

| Estándar | Comportamiento |
|----------|----------------|
| Trazabilidad | Cada llamada abre una traza nueva (o continúa la que recibe en `traza:`) y envía `traceparent`. Cada intento, reintentos incluidos, es un tramo nuevo con el mismo `trace_id` |
| Seguridad | Si `token` devuelve un JWT, envía `Authorization: Bearer ...`. Un 401 llama a `alNoAutorizado` |
| Tolerancia a fallos | Timeout de 2 s por intento. Hasta 3 reintentos con *backoff* (200, 400 y 800 ms) o el `Retry-After` del servidor, solo en métodos idempotentes (`GET`, `HEAD`, `OPTIONS`, `PUT`, `DELETE`) y solo ante un tiempo agotado, un error de conexión, 502, 503 o 504. `POST` y `PATCH` nunca se reintentan (p. ej. `POST /campanas`) |
| Errores | Todo fallo es un `ErrorApi` con un `Problema` (RFC 9457): el `problem+json` del servicio o, si no lo hay, uno legible con el `trace_id` de la petición. Sin respuesta, `status` es `0` |
| Logs | Una línea JSON por llamada con los 7 campos del estándar: `GET /api/v1/ciudadanos 200 35 ms`. Se registra la ruta **sin la consulta**, que puede traer un DNI. Un 4xx es `WARN`; un 5xx o un fallo sin respuesta, `ERROR`; cada reintento, `WARN` |

Un `Retry-After` con fecha, o mayor que `esperaMaxima` (10 s), no se espera: con fecha se usa el
*backoff* y, si pide más de 10 s, la llamada falla sin reintentar.

## Logs

```dart
registro.info('tablero cargado'); // sin trace_id: usa uno nuevo
registro.warn('sin datos de la región', traceId: respuesta.traceId);
```

```json
{"timestamp":"2026-12-04T21:15:30.123Z","level":"INFO","service":"app-tablero","version":"0.1.0","node":"web","trace_id":"4bf92f3577b34da6a3ce929d0e0e4736","message":"GET /api/v1/indicadores 200 35 ms"}
```

En el navegador, cada línea va a la consola. `node` vale `web` salvo que se indique otro.

## Pruebas

```bash
cd chassis/libs/dart
flutter pub get
dart format --output=none --set-exit-if-changed .
flutter analyze --fatal-infos     # very_good_analysis 11.1.0, 0 issues
flutter test --coverage           # cobertura >= 80 % (RNF-APP-02)
```

Las pruebas del cliente usan `MockClient` de `http` para las respuestas y `mocktail` para los
tiempos agotados y los errores de conexión. Las corre el workflow
[`ci-chasis-dart.yml`](../../../.github/workflows/ci-chasis-dart.yml).

## Estructura

```
lib/
├── ated_chasis.dart         # Lo que importa la app
└── src/
    ├── cliente_http.dart    # ClienteAted, RespuestaApi: timeout, reintentos, JWT, logs
    ├── log.dart             # RegistroJson, IdentidadServicio, NivelLog
    ├── problema.dart        # Problema (RFC 9457), ErrorApi, MotivoError
    └── traza.dart           # Traza, leerTraceparent, nuevoId (W3C Trace Context)
test/                        # Una prueba por archivo de lib/src
```

## Requisitos que cubre

[g5-app-tablero.md](../../../docs/criterios-calidad-costos/requisitos-servicios/g5-app-tablero.md):
RNF-APP-02 (cobertura ≥ 80 %), RNF-APP-10 (errores legibles con `trace_id`), RNF-APP-11
(`traceparent` en cada petición), RNF-APP-12 (logs JSON), RNF-APP-13 (timeout y reintentos) y
RNF-APP-19 (JWT y 401).
