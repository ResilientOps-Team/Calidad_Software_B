# Changelog

## 0.1.0 (2026-12-07)


### Funcionalidades

* **padron:** API del padrón y cliente resiliente del motor (PAD-09, 10, 11, 12, 15) ([c5af077](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/c5af077c1ad091f25f8a04507700ceb9eb79d1ef))
* **padron:** API REST de importaciones, ciudadanos, productores y calidad de datos ([3a60903](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/3a60903cbd77ed6a1d9430c859dea96d64c4c1b0))
* **padron:** casos de uso para importar, consolidar y consultar (PAD-09, 10, 11, 12) ([1b2f313](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/1b2f3135612dabe76a3b0874b13621c814b099a7))
* **padron:** cliente HTTP del motor con timeout, reintento y cortacircuitos (PAD-15) ([eae91c5](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/eae91c5330a87ffdd9e9ba18461cee15aa4fbd9d))
* **padron:** cultivo y región sin tildes ni mayúsculas, y escritura por lotes ([0ce7647](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/0ce7647a16c5be7ec3f3f8598612d10915c2dc18))
* **padron:** esqueleto, dominio de fusión y parsers de las tres fuentes (PAD-02, 04, 06, 07, 08) ([869df69](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/869df697c2e511556b4fa2c0e3ede782f555d0cd))
* **padron:** esquema de la base y puertos de persistencia (PAD-13) ([1d2fcd5](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/1d2fcd5fa0246cd40b87fceaf494531cadd14710))
* **padron:** limpieza de DNI, separación de apellidos y tipos de inconsistencia (PAD-07) ([d4c7dbd](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/d4c7dbde203983f158d11baca55cb4256d772e14))
* **padron:** openapi.yaml v1 del padrón (PAD-03) ([f0d9e96](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/f0d9e96ac591313d23969a4d1765c0d202ac39dd))
* **padron:** openapi.yaml v1 del padrón con importaciones, ciudadanos y calidad (PAD-03) ([79add4e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/79add4e83d0a342a7f7d70768d6563b05ca81f11))
* **padron:** OWASP Dependency-Check, Gatling, SLIs y postmortem (PAD-21…24) ([429ab36](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/429ab362a5c6f1afde0e28cedfd66a05450940a1))
* **padron:** OWASP, Gatling, SLIs y postmortem (PAD-21…24) ([cefe8f7](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/cefe8f71e41801049dce28d237d3e04422684627))
* **padron:** parsers de CSV para MINSA, MINAGRI y PRODUCE con pruebas parametrizadas (PAD-07) ([c1931f4](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/c1931f44397cfe259d0c86a25c78cde6812a65a3))
* **padron:** persistencia en CockroachDB con Flyway y Testcontainers (PAD-13) ([25eaf8f](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/25eaf8fbf06bb34463314ec18ebf45d607673f97))
* **padron:** reglas de fusión del dominio con el motor mockeado (PAD-06) ([c77369e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/c77369ec66238569e3f6696db1370c1904b8d533))
* **padron:** repositorios JDBC para CockroachDB y cableado del chasis (PAD-13) ([92dcdad](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/92dcdad82b0a3c154cfa395719de0e3e53045ae4))
* **padron:** verde, calcula el dígito con la suma ponderada y la tabla (PAD-04) ([8477292](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/8477292e218b1cadca6fab9dc42c155cd4ede23c))
* **padron:** verde, calcula la letra verificadora (PAD-04) ([aa21fda](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/aa21fda05ddfe86d2393df3063986946c8331442))
* **padron:** verde, devuelve el dígito de 00000000 (PAD-04) ([a51a3f7](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/a51a3f731c78096906b1a3ec9105b146f257bf04))
* **padron:** verde, valida el DNI y comprueba el verificador (PAD-04) ([d915829](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/d91582924e63d645dca852eeb357523b716b383c))


### Correcciones

* **padron:** cuenta las palabras de los nombres con cualquier tipo de espacio ([5827b01](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/5827b0108a6351ecfc11bffa4cfd09061dadf5d6))
* **padron:** estabiliza OWASP sin OSS Index y sube Jackson 2.21.5 ([7fde383](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/7fde38371ecd2c1e36a41ecf2ec082d5491a709f))
* **padron:** limpia el gate OWASP de Dependency-Check (PAD-21) ([5b1db1e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/5b1db1e572357524afa252ca9074ded5eb0fedae))
* **padron:** usa Tomcat embed 10.1.62 publicado en Central ([eb5752c](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/eb5752c5b0a61e84aaaa0b8779939b3c063e9cea))


### Refactorización

* **padron:** reduce complejidad de Dni, Solicitudes y PoliticaFusion ([33d6d6f](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/33d6d6f943f9c3d91d3bdc560f1ea06f87aba67a)), closes [#55](https://github.com/ResilientOps-Team/Calidad_Software_B/issues/55)
* **padron:** reduce complejidad de Dni, Solicitudes y PoliticaFusion (PAD-19) ([2b9f377](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/2b9f377335771bfd77825baa2a3c59a4b9f73484))
* **padron:** una sola clave para dígito y letra, sin excepciones de control (PAD-04) ([eba7935](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/eba7935812f41dc52498bb2366ba460a67ed7b21))


### Documentación

* **padron:** agrega los requisitos de calidad del padrón (PAD-01) ([115124f](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/115124f48f884f2c100b67af196593e17f9d71f8))
* **padron:** alinea openapi y requisitos con la API implementada ([828fff8](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/828fff85a23bbee3eae79319e5443c2b19db0461))
* **padron:** API, qué pasa si el motor no responde y despliegue ([01042f6](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/01042f6d7d1bb442ff7e3e3dd82458a42c4cbd6c))
* **padron:** base de datos, variables ATED_DB_* y pruebas de integración ([0587f3e](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/0587f3e1065c7a65c2999633c16193212e08964f))
* **padron:** contratos Pact del servicio ([04bd7bb](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/04bd7bb5f7b3d86fef505a16d48440205ba53d8c))
* **padron:** reordena el README para no chocar con la sección Calidad ([9ba9445](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/9ba9445b39119e9f6aa2eac29461489a3a0e0f5c))
* **padron:** requisitos de calidad del padrón (PAD-01) ([bd0b7ea](https://github.com/ResilientOps-Team/Calidad_Software_B/commit/bd0b7eab00b50c2f89195669f924170bc80c83bd))
