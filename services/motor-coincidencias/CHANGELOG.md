# Changelog

## [0.2.0](https://github.com/ResilientOps-Team/Calidad_Software_B/compare/motor-coincidencias-v0.1.0...motor-coincidencias-v0.2.0) (2026-12-07)


### Funcionalidades

* **motor:** /agrupar alimenta el histograma del tamano de lote ([fdd3ce8](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/fdd3ce8f92f54005600fa104ce7ff0a2f8c6b3e1)), closes [#77](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/77)
* **motor:** 503 con retry-after cuando /agrupar no tiene cupo ([e597d09](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/e597d09787c7302bb75f1403f98b56b93eea6e16)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** 503 con Retry-After cuando /agrupar no tiene cupo (MOT-08, parte 5a) ([8cb9036](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/8cb9036af84871cb2ff1320b9ce329d74ae70375))
* **motor:** casos de uso y conversion json de los tres endpoints ([648f927](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/648f927106b4b916e7f2123fe5faba84648001bc)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** casos de uso y conversión JSON de los tres endpoints (MOT-08, parte 4a) ([cfd3efd](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/cfd3efd1614265ba8a33dd0499c40257f6fe3da3))
* **motor:** expone el SLI del lote en /metrics y lo documenta ([1679f29](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/1679f2952db969a5dea2502e0bcdd6378b0d89dc)), closes [#77](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/77)
* **motor:** histograma del tamaño de lote de /agrupar ([11c15f3](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/11c15f36a1c041a0cff51668d04886d32bfdfa12)), closes [#77](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/77)
* **motor:** motor --salud para el HEALTHCHECK de la imagen ([b9da24d](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b9da24db62475a6fb371ed4c85802af4c50a3ee6))
* **motor:** motor --salud, el HEALTHCHECK de una imagen sin shell (MOT-11, parte A) ([599d306](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/599d30627967578daead8ca424c191172d38d7d6))
* **motor:** rutas HTTP de /normalizar, /comparar y /agrupar (MOT-08, parte 4b) ([1f11a2c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/1f11a2cb25e82ddc61d8443f4e16a97e4eede443))
* **motor:** rutas http de normalizar, comparar y agrupar ([4ec960b](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/4ec960be9e4839bcab0af3581a6e6ca6cb3df4e3)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** SLI del tamaño de lote de /agrupar en /metrics (MOT-19) ([6bb3ef5](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/6bb3ef5fe04dc8cb578593df37a9775f7d2b980f))
* **motor:** valida las peticiones de /normalizar ([0373a20](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/0373a200e031607041bfa76d57730d12a705e9bf)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** valida los registros de /comparar y /agrupar ([5e77270](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/5e772705c5582ab52765f685cd195979ec7368d2)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** validación 422 de /normalizar (MOT-08, parte 3a) ([7496f4a](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/7496f4a5806bf61183ce8a104abaf013e9124e6d))


### Correcciones

* **plataforma:** pasa la ruta absoluta de compile_commands.json al análisis del motor ([bce1ff4](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/bce1ff48aa31cd168ae3098c35025b0dacc7b621))


### Refactorización

* **motor:** agrupar en fases con helpers puros (CCN 19 a 6) ([70b42e8](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/70b42e81c1ee994619676168718ca785270a9bc9)), closes [#72](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/72)
* **motor:** fechas y espacios de la validacion sin ramas de mas ([cc60672](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/cc606727cf4e7a969aeb897278141b65ff1520fd)), closes [#72](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/72)
* **motor:** los 3 peores por complejidad ciclomática, sin cambio de comportamiento (MOT-14) ([608a0f8](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/608a0f881f9f345fd3b842336dff0245c47c4505))
* **motor:** sin avisos de clang-tidy en el dominio ([42d2aec](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/42d2aec7e9035009d7f8fddec4b11ed4281fbdfc))


### Documentación

* **motor:** como funciona y como correr el analisis estatico ([8e620ba](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/8e620ba0c245ac03e23041ce9e524781e18ca932))
* **motor:** como leer y correr los escenarios BDD ([d7765ee](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/d7765ee26e3be528ec76f1c8884bc54f5aed641a))
* **motor:** complejidad ciclomatica de MOT-14 en el README ([f0738f9](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/f0738f9654f31d35dd666b96e9119a35116dc31e)), closes [#72](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/72)
* **motor:** documenta el orden de los errores 422 ([0ec4eef](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/0ec4eefd69b2ab0f27d30397dc1f4a0d2b1dc0fd)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** documenta la admision de /agrupar y las rutas del contrato ([21800d3](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/21800d3061084930fc83333783737d5c405529b1)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** ejemplos con curl contra el motor y la prueba del contrato ([55f8624](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/55f8624e2aa482ac785cb2ee2daadf001c553838)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** ejemplos del contrato iguales a las respuestas del motor ([33db8aa](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/33db8aa4904551955a0741f487306ddc8a690646)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** motor --salud en el README ([4fb2400](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/4fb24006704ab41d5f94309f4e50899105154662))
* **motor:** seccion de la imagen Docker en el README ([a7b0042](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a7b0042b46453df7de48838a2504df5eae39ce00))

## 0.1.0 (2026-12-06)


### Funcionalidades

* **motor:** agrega esqueleto CMake con GoogleTest ([#2](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/2)) ([1952042](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/19520424c02dff4e33de58888948b501c7f1cb00))
* **motor:** agrega esqueleto CMake del servicio con GoogleTest ([05d233a](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/05d233a9fab4850ba62071699a906a1c5680596e))
* **motor:** expone normalizar_registro y comparar_normalizados ([9d19a95](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/9d19a9596390b1380c623463d3dde698fc30ae73))
* **motor:** implementa agrupar con blocking y union-find ([743921c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/743921cbaac3d983cd3d201957bc51a604ed57da))
* **motor:** implementa comparar con jw ponderado por campo ([f63ab0e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/f63ab0e9fab1e6f53b90363a649e4db9263a4e65))
* **motor:** implementa normalizacion con tabla utf-8 del alfabeto espanol ([938a799](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/938a799894462435812421d9c4583433ec45b254))
* **motor:** implementa similitud jaro-winkler con prefijo de winkler ([a8676fc](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a8676fc3aa5c9c8e8d0966f6d3b70f90b9575420))
* **motor:** jaro-winkler compara code points utf-8, no bytes ([fe77034](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/fe7703477a6a161e249fa6f4457c388d3f205e4d))
* **motor:** lectura segura del cuerpo json (MOT-08, parte 2) ([ff03a89](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/ff03a89455c7fcaa1baf4bd4149db0101d5a82c0))
* **motor:** lee el cuerpo json con topes y claves unicas ([62bfd8a](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/62bfd8a21e7097404d6979fa65dbffc994bcdeb1)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** servidor http con el chasis instalado ([7bff49c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/7bff49c017f82b8bf32482697ffb09ed9e73776d)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** servidor http con el chasis instalado (MOT-08, parte 1) ([e2588fa](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/e2588fa7903cfda41623726004eee2d73e64f8fb))


### Correcciones

* **motor:** alinea jaro-winkler con strcmp95 (truncado y umbral del bono) ([5138b98](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/5138b98f0e8dbd41841737a39bb9d367432a7071))
* **motor:** evita el falso aviso de g++-12 en el generador del benchmark ([d53dd67](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/d53dd676d0982f59d76d2c5b10004d4e93e08c59))
* **motor:** umbral inclusivo sobre el score redondeado del contrato ([2fd74bc](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/2fd74bc0d8a92bc8a73c57c92a69291023d1bac8))


### Rendimiento

* **motor:** agrupar normaliza cada registro una sola vez ([62d10df](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/62d10df9a69b7b1e6719fecdb05d06e1de4d2f02))


### Refactorización

* **motor:** aplica las observaciones de la revisión del esqueleto ([bbdd8f5](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/bbdd8f5db77104c0945a4aaf639d5fa9059d26ba))
* **motor:** incluye cstddef y precisa el comentario del bloque ([909917c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/909917c485e4b77a9f5d6e656637eda8fb505c36))
* **motor:** tabla de particulas y formula de jaro legible ([2267e92](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/2267e921bfac21a4f4cfe8e55fe850f4cface343))


### Documentación

* **motor:** agrega contrato openapi v1 de normalizar, comparar y agrupar ([b2cb983](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b2cb9833335be3df58cbcae8fe3c37b9ecda66e4)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** agrega ejemplos del contrato con tildes y eñe ([a6fc389](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a6fc389f0227e719851da3b8db62e9aa0198a1bc)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** agrega endpoints de salud y metricas al contrato ([cfc4078](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/cfc4078bb70139212e585bad053fff9238e968de)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** contrato openapi v1 del motor de coincidencias ([2b8a40b](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/2b8a40bb61e9b40abf3988a2fd9b41a86e511b8b))
* **motor:** documenta el algoritmo jw-ponderado-1 y la eleccion de metrica por campo ([c49aa20](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/c49aa208ffca9a42e662baa4c3a2fc998526c064))
* **motor:** documenta el fuzzing y precisa la cifra de la validacion diferencial ([275407e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/275407e20958edd556051201d6aa899761bd3e34))
* **motor:** documenta el servidor http, la conformidad y tsan ([87b8a7e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/87b8a7ed39bbebd3d28d4cba6854bdc0f9e474cb)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** documenta el tipo de problema de validacion ([54ce5cc](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/54ce5cc242378473a4fa7b895f46d93fc2f52b96)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** documenta el umbral inclusivo y los limites del blocking ([7d8434d](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/7d8434de3c58b0b22679d4e89ca8c4128dd3a45b))
* **motor:** documenta los benchmarks y la referencia de rendimiento ([b304344](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b304344fbd535726d9154eeef05114285f802373))
* **motor:** documenta los nuevos casos de 422 del contrato ([5ea318c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/5ea318c80eb513641d17b562a3c4ac5c275fa405)), closes [#8](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/8)
* **motor:** documenta memoria y ub en ci con los errores reales corregidos ([8947bf3](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/8947bf3955929bad48c7a0714af8abbe1a702514))
* **motor:** explica como generar el reporte de cobertura ([b7b7a38](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/b7b7a38d59b3f53a663832883e31aed466cda629)), closes [#7](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/7)
* **motor:** explica como revisar el contrato y levantar el mock ([1fac865](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/1fac865fc99ae413405d58ee860dfca80d4be05d)), closes [#3](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/3)
* **motor:** explica la ci del motor y como reproducir la version minima ([da09b45](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/da09b4599cb19bd7bdcb1fbaab0b47d257011e11)), closes [#70](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/70)
* **motor:** precisa que herramienta encontro cada error y el aporte de valgrind ([bffd758](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/bffd758c6ca3578b46cc71009a7691f20fc779e1))
