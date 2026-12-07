# Changelog

## [0.2.0](https://github.com/ResilientOps-Team/Calidad_Software_B/compare/eventos-trazabilidad-v0.1.0...eventos-trazabilidad-v0.2.0) (2026-12-07)


### Funcionalidades

* **eventos:** expone /metrics con latencia y errores por ruta (EVT-18) ([668d4a7](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/668d4a7289c7853a54bbc2bd5483223d18833689))
* **eventos:** persistencia en CockroachDB con Alembic (EVT-09) ([41e1b0c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/41e1b0c124048f4eb197c19bbac787d99d36e915))
* **eventos:** persistencia en CockroachDB con Alembic (EVT-09) ([7f7bf37](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/7f7bf3745e22ddd3f98c6045934434890f0edfb1))
* **eventos:** publica evento.registrado en RabbitMQ (EVT-10) ([ca8a56c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/ca8a56cfdbd5d44406e8ea0e4f14f7bff6781ba9))
* **eventos:** publica evento.registrado en RabbitMQ (EVT-10) ([f5078d9](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/f5078d977d875d2e1f4ddcd4efb97390a5c8bf51))


### Refactorización

* **eventos:** divide la validación de EventoEntrada en métodos por regla ([57768da](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/57768da31fb1fdf2b387d473fa3d1c820d2ea06b))
* **eventos:** evita sombrear app dentro de crear_app ([a8eb8cf](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a8eb8cfc88bf5babf9400b4dee1b9e416f6b3d60))
* **eventos:** extrae los datos de ubicación de EnriquecedorEvento.derivar ([bb1d714](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/bb1d71480d366941beae2c33d5bae63a9bd3906b))
* **eventos:** separa el filtro por fecha y el armado de calcular_indicadores ([7b9d238](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/7b9d2386b1247350072aab03804a54d27fdd623e))

## 0.1.0 (2026-12-06)


### Funcionalidades

* **eventos:** agrega base del servicio de eventos con trazabilidad ([3b63d9f](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/3b63d9f9870bb6d3bde506908befc6d8d49ace5a))
* **eventos:** contrato openapi.yaml v1 (EVT-03) ([70cbf46](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/70cbf46833823774333a5aa6776cc16eaf167a2e))
* **eventos:** enriquece cada evento con ubigeo, región, macro-región y datos temporales ([fbd816c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/fbd816cd5672b0ba60cb87daddfa8a2ab6dd9ca9))
* **eventos:** eventos trazabilidad base ([b4e4e98](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b4e4e9847452ad40243baf7c8ea72ec723b483ba))
* **eventos:** indicadores por región, provincia o distrito ([fb5a287](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/fb5a2870ae7880d5a459139d4c9563986bef928f))
* **eventos:** kata ubigeo - catálogo que deriva distrito, provincia, región y macro-región (verde) ([85a2f43](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/85a2f4307cd9b2f8bff33bf5e311af4a74def4c3))
* **eventos:** un evento de 7 campos deriva 22 datos ([9ff0419](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/9ff0419a780eeb575e3e6cc0dbbc8e7273b31bef))


### Refactorización

* **eventos:** deja solo los comentarios que explican reglas del dominio ([972370d](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/972370dadb234f2037fb84cfade90bc752bddec2))
* **eventos:** kata ubigeo - tabla de macro-región por departamento y validación unificada ([18c24d0](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/18c24d0744e4e6682056b3514b8d43ba4743fbae))
