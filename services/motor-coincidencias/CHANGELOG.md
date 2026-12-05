# Changelog

## 0.1.0 (2026-12-05)


### Funcionalidades

* **motor:** agrega esqueleto CMake con GoogleTest ([#2](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/2)) ([1952042](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/19520424c02dff4e33de58888948b501c7f1cb00))
* **motor:** agrega esqueleto CMake del servicio con GoogleTest ([05d233a](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/05d233a9fab4850ba62071699a906a1c5680596e))
* **motor:** implementa normalizacion con tabla utf-8 del alfabeto espanol ([938a799](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/938a799894462435812421d9c4583433ec45b254))
* **motor:** implementa similitud jaro-winkler con prefijo de winkler ([a8676fc](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a8676fc3aa5c9c8e8d0966f6d3b70f90b9575420))
* **motor:** jaro-winkler compara code points utf-8, no bytes ([fe77034](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/fe7703477a6a161e249fa6f4457c388d3f205e4d))


### Refactorización

* **motor:** aplica las observaciones de la revisión del esqueleto ([bbdd8f5](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/bbdd8f5db77104c0945a4aaf639d5fa9059d26ba))
* **motor:** tabla de particulas y formula de jaro legible ([2267e92](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/2267e921bfac21a4f4cfe8e55fe850f4cface343))


### Documentación

* **motor:** agrega contrato openapi v1 de normalizar, comparar y agrupar ([b2cb983](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b2cb9833335be3df58cbcae8fe3c37b9ecda66e4)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** agrega ejemplos del contrato con tildes y eñe ([a6fc389](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a6fc389f0227e719851da3b8db62e9aa0198a1bc)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** agrega endpoints de salud y metricas al contrato ([cfc4078](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/cfc4078bb70139212e585bad053fff9238e968de)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** contrato openapi v1 del motor de coincidencias ([2b8a40b](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/2b8a40bb61e9b40abf3988a2fd9b41a86e511b8b))
* **motor:** documenta el tipo de problema de validacion ([54ce5cc](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/54ce5cc242378473a4fa7b895f46d93fc2f52b96)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** explica como generar el reporte de cobertura ([b7b7a38](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b7b7a38d59b3f53a663832883e31aed466cda629)), closes [#7](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/7)
* **motor:** explica como revisar el contrato y levantar el mock ([1fac865](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/1fac865fc99ae413405d58ee860dfca80d4be05d)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
