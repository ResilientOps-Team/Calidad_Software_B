# Changelog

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
