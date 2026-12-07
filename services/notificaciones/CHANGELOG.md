# Changelog

## [0.2.0](https://github.com/ResilientOps-Team/Calidad_Software_B/compare/notificaciones-v0.1.0...notificaciones-v0.2.0) (2026-12-07)


### Funcionalidades

* **notificaciones:** adaptador RabbitMQ de la cola con ack manual y DLQ (EVT-17) ([2b0d6e2](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/2b0d6e2a9aa666606e5be6ed192b586823db0be6))
* **notificaciones:** adaptador RabbitMQ de la cola con ack manual, DLQ y reconexión (EVT-17) ([74ab8aa](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/74ab8aa50678020f65e12978e48c9d7660f86a59))
* **notificaciones:** campañas en CockroachDB compartidas entre API y workers (EVT-17) ([6b0abf0](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/6b0abf0ab0ad0693a1129d623f46cb7800e00d36))
* **notificaciones:** cliente del padrón con circuit breaker y campaña en espera (NOT-07) ([75e2022](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/75e20225944ff90ad7f48c4652bf238aee1fe59c))
* **notificaciones:** cliente del padrón con timeout, reintentos y circuit breaker (NOT-07) ([03721a0](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/03721a06e31dde12cbbb4c7bad7ea7cdc7d3d25f))
* **notificaciones:** corredor del experimento de escalabilidad con 1, 3 y 5 workers (EVT-17) ([38fe172](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/38fe1727be877d4fffdf18cb3cb902b8d7cc20c3))
* **notificaciones:** el worker expone /metrics y Prometheus lo descubre por réplica (EVT-18) ([d790ccc](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/d790cccd98decb666a3383020bf409750b26291f))
* **notificaciones:** el worker registra el tiempo de entrega para el SLO de campañas (EVT-18) ([b2e4995](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b2e499545b883e39e8ac1c07c75cdbfa2ba10aeb))
* **notificaciones:** el worker usa modificar atómico y se guarda antes de publicar (EVT-17) ([60e8472](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/60e84725db9811ac714dc1295ad017871e90aed7))
* **notificaciones:** experimento de escalabilidad con 1, 3 y 5 workers (EVT-17) ([5338189](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/5338189aab3a03481ba67f0c0f00b043ee1df011))
* **notificaciones:** expone /metrics con SLIs de entrega y profundidad de cola (EVT-18) ([06097ba](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/06097bac41417ad6aba345bef6cedac5c4a2f595))
* **notificaciones:** GET /campanas/{id} con avance y throughput (NOT-05) ([a7fbbfd](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a7fbbfd0f6dc819432c33f2fed981248bdd62358))
* **notificaciones:** GET /campanas/{id} con avance y throughput (NOT-05) ([a6aed58](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a6aed58a0db7723204dcfb99dbd10cdcd96377cb))
* **notificaciones:** latencia de envío configurable en el SMTP en memoria (EVT-17) ([a999aee](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a999aee38a3f7b4590bdd099d68de7e9985304f2))
* **notificaciones:** registra el tiempo de entrega del worker para el SLO 4 (EVT-18) ([d66e713](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/d66e713a460f7eef059587c1bfe59e8b3bb884d2))
* **notificaciones:** repositorio de campañas en CockroachDB compartido por API y workers (EVT-17) ([9f1ca61](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/9f1ca619b61573ad215f3fa2653ac4e1508bfb82))
* **notificaciones:** resumen, CSV y gráfico SVG del experimento de escalabilidad (EVT-17) ([6a58ec7](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/6a58ec75e94a8f4136072a7b541780d9a00bf773))
* **notificaciones:** worker SMTP mock con ack, retry y DLQ (NOT-04) ([7598918](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/759891884b7097a3fd8c10869e683d6d8b220e7e))
* **notificaciones:** worker SMTP mock con ack, retry y DLQ (NOT-04) ([eb7d26e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/eb7d26e6541239b949edc53e2ef7942c15643a88))


### Rendimiento

* **notificaciones:** el worker lee cada campaña una vez en lugar de una vez por mensaje (EVT-17) ([194116c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/194116c8ec5ca32ea7f34ed4c3b1f84ededa3089))
* **notificaciones:** el worker lee cada campaña una vez en lugar de una vez por mensaje (EVT-17) ([563e4c6](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/563e4c6fadf83a1119aed685cff67e8494d037fd))
* **notificaciones:** el worker vuelca los conteos por lotes y confirma después (EVT-17) ([ffca873](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/ffca8736b1653fc80d1c9b8b4ecf68be2c1cee06))
* **notificaciones:** el worker vuelca los conteos por lotes y confirma después (EVT-17) ([6cd66fb](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/6cd66fb6961000773b00ce79ff6ba9b57a15defe))
* **notificaciones:** encolar una campaña publica por lotes en una transacción (EVT-17) ([5ec8e63](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/5ec8e6305e0d65d212d00c97e36f3763d2ffd667))
* **notificaciones:** encolar una campaña publica por lotes en una transacción (EVT-17) ([d6e945c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/d6e945cc5b8e65d067252c8ec737727909705223))


### Refactorización

* **notificaciones:** corrige tipos de los puertos para pasar mypy y evita sombrear app ([70724d1](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/70724d1613edd0c1c31b3e4cb222bc87bbd9f342))
* **notificaciones:** divide _con_reintentos del cliente del padrón en métodos pequeños ([399721e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/399721e63ee91d7cadc3a17192950f83654c3bf5))
* **notificaciones:** extrae la normalización a UTC de Campana.mensajes_por_segundo ([cd4b43f](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/cd4b43f922fb478a905881519f99dfa511ff734e))
* **notificaciones:** reduce la complejidad de los 3 peores code smells (EVT-14) ([8f858ab](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/8f858ab60ae943e7709f41f55868d408fd6ab9a0))
* **notificaciones:** separa el enfriamiento y el registro de fallos del circuit breaker ([6f82a00](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/6f82a00f422d5a2dd1a48c74e499f51a7ad6c7ce))


### Documentación

* **notificaciones:** resultado del experimento con 1, 3 y 5 workers y cómo repetirlo (EVT-17) ([c1b74a4](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/c1b74a4ce46fdd83fe37fcc61a318702cafdb73d))

## 0.1.0 (2026-12-06)


### Funcionalidades

* **notificaciones:** agrega esqueleto FastAPI, worker y openapi v1 ([f125354](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/f12535479a698050c0767937321220929d13a9b5))
* **notificaciones:** agrega esqueleto FastAPI, worker y openapi v1 ([24cd404](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/24cd404d06d6bad9d418f08b6771d05a89718782)), closes [#90](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/90)
