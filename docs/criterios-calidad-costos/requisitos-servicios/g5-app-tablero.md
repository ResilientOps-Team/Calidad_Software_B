# Requisitos de calidad · G5 · app-tablero

Tarea **APP-01** ([#107]). Concreta, para la app Flutter web del G5, los requisitos generales de
[01-criterios-y-requisitos-de-calidad.md](../01-criterios-y-requisitos-de-calidad.md) (modelo
ISO/IEC 25010). Cada requisito indica cómo se mide y qué tarea del backlog
([g5-app-tablero.md](../../proyecto/05-tareas/g5-app-tablero.md)) lo verifica.

La app es un **cliente**: no expone APIs propias y consume `padron-ciudadano`,
`eventos-trazabilidad` y `notificaciones` a través del gateway (`:8080`). Por eso sus requisitos se
centran en la experiencia de uso, el tiempo de carga, la accesibilidad, la forma en que consume los
contratos y cómo se comporta cuando un servicio falla. Los requisitos que la app necesita de otros
grupos están en la sección [Requisitos hacia los proveedores](#requisitos-hacia-los-proveedores).

Umbrales clave del criterio de aceptación de APP-01:

| Umbral | Valor |
|--------|-------|
| Cobertura de pruebas de la app | **≥ 70 %** (≥ 80 % en `chassis/libs/dart`) |
| Análisis estático | **0 issues** de `dart analyze` con `very_good_analysis` |
| Tiempo de carga inicial | **< 3 s** hasta el primer frame, en las condiciones de [Cómo se mide el tiempo de carga](#cómo-se-mide-el-tiempo-de-carga) |

## Requisitos de la app

| ID | ISO/IEC 25010 | Requisito | Umbral | Cómo se mide | Verifica | Concreta |
|----|---------------|-----------|--------|--------------|----------|----------|
| RNF-APP-01 | Mantenibilidad (capacidad de prueba) | Cobertura de líneas de la app (`domain`, `application`, `api` y `presentation`) | ≥ 70 % | `flutter test --coverage` en el workflow reutilizable `reutilizable-flutter.yml` con `coverage-min: 70` (el build falla si baja) | APP-06 [#112], APP-07 [#113], APP-13 [#119] | RNF-MAN-02 |
| RNF-APP-02 | Mantenibilidad (capacidad de prueba) | Cobertura de `chassis/libs/dart` | ≥ 80 % | `flutter test --coverage` en la librería | APP-05 [#111] | RNF-MAN-01 |
| RNF-APP-03 | Mantenibilidad (analizabilidad) | Análisis estático estricto | 0 issues (errores, advertencias e *infos*) | `dart analyze --fatal-infos` con `very_good_analysis` en `analysis_options.yaml` (el ejemplo del G1 usa `flutter_lints`; la app lo reemplaza) | APP-14 [#120] | — |
| RNF-APP-04 | Eficiencia (comportamiento temporal) | Tiempo de carga inicial de la app | < 3 s hasta el primer frame (mediana de 5 corridas) | Ver [Cómo se mide el tiempo de carga](#cómo-se-mide-el-tiempo-de-carga) | APP-18 [#124] | — |
| RNF-APP-05 | Eficiencia (utilización de recursos) | Tamaño de la descarga inicial | ≤ 5 MB transferidos (comprimidos) con la caché vacía; línea base y ajuste en APP-18 | Pestaña *Network* / reporte de Lighthouse sobre la imagen Nginx con compresión activa | APP-12 [#118], APP-18 [#124] | — |
| RNF-APP-06 | Eficiencia (comportamiento temporal) | Respuesta de la interfaz tras una acción (búsqueda por DNI, cambio de nivel geográfico) | Indicador de carga visible en ≤ 100 ms; datos en ≤ 1 s con APIs dentro de su SLO (p95 ≤ 300 ms) | Widget tests (estado *cargando* inmediato); prueba E2E con cronómetro | APP-07 [#113], APP-11 [#117] | RNF-EFI-01 |
| RNF-APP-07 | Usabilidad (accesibilidad) | Accesibilidad de las pantallas | Lighthouse *Accessibility* ≥ 90 con el árbol de semántica activo; WCAG 2.1 AA | Semántica habilitada al inicio (`ensureSemantics`); Lighthouse en APP-18; `meetsGuideline(textContrastGuideline)` y `labeledTapTargetGuideline` en los widget tests | APP-07 [#113], APP-18 [#124] | — |
| RNF-APP-08 | Usabilidad (accesibilidad) | El semáforo (verde/ámbar/rojo) no depende solo del color | 100 % de los estados con texto e ícono además del color | Widget test por estado del semáforo | APP-04 [#110], APP-09 [#115] | — |
| RNF-APP-09 | Usabilidad (operabilidad) | Cada pantalla muestra los estados *cargando*, *vacío*, *error* y *datos* | 4 estados × 6 pantallas, cada uno con su test | Widget tests con datos de ejemplo | APP-07 [#113] | — |
| RNF-APP-10 | Usabilidad (protección contra errores) | Los errores *Problem Details* (RFC 9457) se muestran con `title` y `detail` legibles y el `trace_id` copiable | 100 % de las respuestas 4xx/5xx; nunca una pantalla en blanco ni una traza técnica | Pruebas del cliente HTTP con respuestas `application/problem+json` simuladas; widget test del estado *error* | APP-05 [#111], APP-07 [#113] | — |
| RNF-APP-11 | Mantenibilidad (analizabilidad) | Cabecera W3C `traceparent` en cada petición saliente | 100 % de las peticiones | Pruebas unitarias del cliente HTTP de `chassis/libs/dart` | APP-05 [#111] | RNF-MAN-03 |
| RNF-APP-12 | Mantenibilidad (analizabilidad) | Logs del cliente en JSON con los campos del estándar (`timestamp`, `level`, `service`, `version`, `trace_id`, `message`) | 100 % de los logs de la app | Pruebas unitarias del *logger* | APP-05 [#111] | RNF-MAN-03 |
| RNF-APP-13 | Fiabilidad (tolerancia a fallos) | Timeout y reintentos del cliente HTTP | Timeout ≤ 2 s; 3 reintentos con *backoff* **solo en peticiones idempotentes** (`GET`); `POST /campanas` nunca se reintenta automáticamente | Pruebas con `mocktail` simulando timeouts y 5xx | APP-05 [#111] | RNF-FIA-02 |
| RNF-APP-14 | Fiabilidad (tolerancia a fallos) | Si un servicio falla, el resto del tablero sigue operativo | Solo la pantalla afectada pasa a *error*; las demás responden | Prueba E2E apagando un servicio en el compose | APP-08 [#114], APP-11 [#117] | — |
| RNF-APP-15 | Fiabilidad (disponibilidad) | Estado de la plataforma ante la caída de `nodo-centro` | 3/3 nodos → verde; 2/3 (hay mayoría) → ámbar; < 2/3 → rojo. Con `nodo-centro` apagado, la plataforma en ámbar y los servicios en verde | Simulación "Terremoto en Lima" | APP-09 [#115], APP-20 [#126] | — |
| RNF-APP-16 | Adecuación funcional (corrección) | Regla del semáforo de SLOs | Verde si cumple el SLO; ámbar si lo cumple pero está dentro del 10 % del umbral; rojo si lo incumple (el margen se fija en la kata) | Kata TDD con historial rojo → verde → refactor | APP-04 [#110] | — |
| RNF-APP-17 | Adecuación funcional (completitud) | Avance en vivo de una campaña | Actualización cada ≤ 2 s; el sondeo se detiene en `completada` o `fallida` | Widget test con reloj simulado; E2E de CU-06 | APP-08 [#114], APP-11 [#117] | — |
| RNF-APP-18 | Compatibilidad (interoperabilidad) | Modelos y repositorios coinciden con los contratos `openapi.yaml` de padrón, eventos y notificaciones | 0 diferencias de campos, tipos o nulabilidad | Validación de respuestas contra OpenAPI o Pact como consumidor del gateway | APP-03 [#109], APP-06 [#112], APP-10 [#116] | — |
| RNF-APP-19 | Seguridad (confidencialidad) | Toda petición a `/api/v1/*` lleva `Authorization: Bearer <JWT>`; un 401 lleva de vuelta al inicio de sesión | 100 % de las peticiones no públicas | Pruebas del cliente HTTP y del flujo de sesión | APP-05 [#111], APP-08 [#114] | RNF-SEG-01 |
| RNF-APP-20 | Seguridad (confidencialidad) | El JWT no se guarda en `localStorage` | Token solo en memoria (o `sessionStorage` si se justifica en un ADR) | Revisión de código + prueba unitaria del almacén de sesión | APP-08 [#114] | — |
| RNF-APP-21 | Seguridad (autenticidad) | Las pantallas visibles dependen del rol (`funcionario`, `autoridad`, `operador`); la autorización real la hace el backend | Ninguna pantalla accesible fuera de su rol | Widget tests por rol | APP-07 [#113], APP-08 [#114] | — |
| RNF-APP-22 | Mantenibilidad (modificabilidad) | Calidad del dominio | Mutation score ≥ 60 % en `lib/src/domain`; `domain` no importa `package:flutter` | `mutation_test`; chequeo de imports en CI | APP-15 [#121], APP-16 [#122] | — |
| RNF-APP-23 | Portabilidad (adaptabilidad) | Navegadores soportados | Últimas 2 versiones de Chrome, Edge y Firefox | E2E en Chrome headless (CI) + prueba manual en Firefox antes de cada release | APP-11 [#117] | — |
| RNF-APP-24 | Portabilidad (instalabilidad) | Imagen Docker | Build web → Nginx **no root**, `HEALTHCHECK`, imagen base fijada por versión, servida en `:8090` | Dockerfile multi-etapa; `docker compose up` | APP-12 [#118] | — |

## Cómo se mide el tiempo de carga

Flutter web dibuja en un *canvas*, así que métricas como LCP no reflejan bien cuándo la app está
lista. Por eso RNF-APP-04 se mide así:

| Condición | Valor |
|-----------|-------|
| Build | `flutter build web --release` con el renderer por defecto |
| Servidor | Imagen de APP-12 (Nginx con compresión gzip o brotli) levantada con el compose |
| Navegador | Chrome headless, caché vacía, ventana de 1366 × 768 |
| Red | Perfil *desktop* de Lighthouse (sin la limitación móvil por defecto) |
| Métrica principal | Tiempo desde la navegación hasta el evento `flutter-first-frame` |
| Métrica secundaria | Reporte completo de Lighthouse (*Performance* y *Accessibility*), guardado como artefacto |
| Muestras | 5 corridas; se reporta la mediana |
| Evidencia | Reporte en `services/app-tablero/docs/rendimiento/` y artefacto del job de CI (APP-18) |

## Requisitos comunes

| ID | Requisito | Umbral | Verifica | Concreta |
|----|-----------|--------|----------|----------|
| RNF-G5-01 | Sin vulnerabilidades conocidas en dependencias de `pub` | 0 (`dart pub outdated` + Dependabot para `pub`) | APP-17 [#123] | — |
| RNF-G5-02 | Sin secretos en el código ni en el bundle; la configuración (p. ej. `ATED_GATEWAY_URL`) llega en tiempo de ejecución desde un `config.json` que Nginx genera a partir de variables `ATED_*` | 0 hallazgos | Revisión de PR, secret scanning (PLT-24 [#35]) | RNF-SEG-02 |
| RNF-G5-03 | Complejidad ciclomática por función | ≤ 10 | Sonar (PLT-23 [#34]) | — |
| RNF-G5-04 | Sin lógica de negocio en los widgets; ningún método `build` con más de 80 líneas | 0 casos en Sonar / revisión | APP-15 [#121] | — |
| RNF-G5-05 | Commits con Conventional Commits y ámbito `tablero` | 100 % (commitlint) | Check *Validar mensajes de commit* | — |
| RNF-G5-06 | Versión semántica de la app gestionada por release-please (`package-name: app_tablero`, `release-type: dart`) | Tags `app-tablero-vX.Y.Z` | PLT-21 [#32], PR [#128] | — |

## Requisitos hacia los proveedores

Para cumplir los requisitos anteriores, la app depende de otros grupos. Esto surge de revisar los
contratos de los PRs [#11] y [#129] (APP-03) y los documentos de tareas de G1, G2 y G4:

| # | Necesidad de la app | Proveedor | Tarea / PR | Requisito que lo exige |
|---|---------------------|-----------|------------|------------------------|
| P-01 | CORS en el gateway para el origen de la app (`:8090`) | G1 | PLT-15 [#26] | RNF-APP-06, RNF-APP-19 |
| P-02 | Una fuente con el estado de los 3 nodos de BD (Prometheus, la API de CockroachDB o un endpoint del gateway) y una ruta en el gateway para el `/health` de cada servicio | G1 | PLT-13 [#24], PLT-14 [#25], PLT-26 [#37] | RNF-APP-15 |
| P-03 | Integrantes en el equipo `@ResilientOps-Team/g5-tablero` para que funcione la revisión obligatoria del CODEOWNER | G1 | PLT-05 [#16] | Todos (sin revisión del CODEOWNER no se fusiona ningún PR) |
| P-04 | Contrato `openapi.yaml` del padrón | G2 | PAD-03 [#44] | RNF-APP-18 |
| P-05 | `GET /ciudadanos?dni=` con linaje de fuentes y `GET /calidad-datos` | G2 | PAD-10 [#62], PAD-12 [#64] | RNF-APP-09, RNF-APP-14 |
| P-06 | `GET /indicadores` con filtro por nivel superior (p. ej. `padre=13`), rango `hasta` y paginación, para bajar de región a provincia y distrito | G4 | EVT-08 [#86], PR [#11] | RNF-APP-06 |
| P-07 | Listado `GET /api/v1/campanas` (hoy solo existe `GET /campanas/{id}`) | G4 | NOT-05 [#94], PR [#133] | RNF-APP-17 |
| P-08 | Un único esquema de error RFC 9457 (eventos lo llama `Problema` y notificaciones `ProblemDetails`, con diferencias en `trace_id` y `errors`) | G4 / G1 | EVT-03 [#81], NOT-01 [#90], PLT-08 [#19] / PR [#138] | RNF-APP-10, RNF-APP-18 |
| P-09 | Nulabilidad válida en OpenAPI 3.1 en notificaciones: `type: [string, "null"]` en lugar de `nullable: true` | G4 | NOT-01 [#90], PR [#129] | RNF-APP-18 |
| P-10 | Quitar el 501 del contrato final de campañas o documentarlo como estado transitorio | G4 | NOT-03 [#92], NOT-05 [#94] | RNF-APP-10 |

## Estado de verificación

**Última actualización:** 2026-12-04. La carpeta `services/app-tablero/` ya existe (PLT-07 [#18], cerrada), pero todavía no tiene código.
El workflow reutilizable de Flutter (PLT-18 [#29]) y release-please (PLT-21 [#32]) ya están en `main`.

| Requisito | Estado | Bloqueo / siguiente paso |
|-----------|--------|--------------------------|
| RNF-APP-16, RNF-APP-08 | Pendiente, **se puede empezar** | Kata APP-04 [#110] (sin dependencias) |
| RNF-APP-18 | Pendiente, **se puede empezar** | Revisión de contratos en los PRs [#11] y [#129]; falta el del padrón (PAD-03 [#44]) |
| RNF-APP-01, RNF-APP-03 | Pendiente, **se puede empezar** | Esqueleto APP-02 [#108] (PLT-07 [#18] cerrada) + `ci-app-tablero.yml` APP-13 [#119] (PLT-18 [#29] cerrada) |
| RNF-APP-09, RNF-APP-21 | Pendiente | Esqueleto APP-02 [#108] y pantallas con datos de ejemplo APP-07 [#113] |
| RNF-APP-22 | En curso | Imports del dominio: `test/arquitectura/capas_test.dart`. Mutation score: APP-16 [#122] en `mutacion-tablero.yml` con [`services/app-tablero/mutacion/dominio.xml`](../../../services/app-tablero/mutacion/dominio.xml) |
| RNF-APP-02, RNF-APP-10 a RNF-APP-13, RNF-APP-19 | Pendiente | `chassis/libs/dart` APP-05 [#111], espera los estándares de PLT-08 [#19] (PR [#138]) |
| RNF-APP-06, RNF-APP-14, RNF-APP-17, RNF-APP-20 | Pendiente | Gateway PLT-15 [#26] y APIs reales (P-04 a P-07) |
| RNF-APP-15 | Pendiente | PLT-14 [#25], PLT-26 [#37] y fuente del estado de los nodos (P-02) |
| RNF-APP-04, RNF-APP-05, RNF-APP-07 | En curso | Medición de APP-18 [#124] en el job `rendimiento` de `ci-app-tablero.yml` ([`services/app-tablero/rendimiento/`](../../../services/app-tablero/rendimiento/medir.mjs)); falta registrar la línea base en `services/app-tablero/docs/rendimiento/` |
| RNF-APP-24 | Pendiente | Dockerfile APP-12 [#118] (PLT-20 [#31]) |
| RNF-APP-23 | Pendiente | E2E APP-11 [#117] |
| RNF-G5-01 a RNF-G5-04 | Pendiente | PLT-23 [#34], PLT-24 [#35] |
| RNF-G5-05 | Se mide | Check de commitlint obligatorio en `main` (PR #127) |
| RNF-G5-06 | Configurado | release-please ya registra `services/app-tablero` (PR [#128]); falta el `pubspec.yaml` con `name: app_tablero` (APP-02 [#108]) |

La sección "Calidad" de [`services/app-tablero/README.md`](../../../services/app-tablero/README.md)
enlaza a este documento. Los umbrales se revisan cada iteración junto con los del documento general.

[#11]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/11
[#128]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/128
[#129]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/129
[#133]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/133
[#138]: https://github.com/ResilientOps-Team/Calidad_Software_B/pull/138
[#16]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/16
[#18]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/18
[#19]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/19
[#24]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/24
[#25]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/25
[#26]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/26
[#29]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/29
[#31]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/31
[#32]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/32
[#34]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/34
[#35]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/35
[#37]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/37
[#44]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/44
[#62]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/62
[#64]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/64
[#81]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/81
[#86]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/86
[#90]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/90
[#92]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/92
[#94]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/94
[#107]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/107
[#108]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/108
[#109]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/109
[#110]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/110
[#111]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/111
[#112]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/112
[#113]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/113
[#114]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/114
[#115]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/115
[#116]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/116
[#117]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/117
[#118]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/118
[#119]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/119
[#120]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/120
[#121]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/121
[#122]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/122
[#123]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/123
[#124]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/124
[#126]: https://github.com/ResilientOps-Team/Calidad_Software_B/issues/126
