# Padrón Ciudadano

Servicio Java 21 · Spring Boot 3 · Maven que importa fuentes heterogéneas, consolida un
**ID único por persona**, guarda el linaje de cada dato y expone segmentaciones. Usa
`motor-coincidencias` para normalizar y agrupar registros.

- **Responsable:** G2 (`@ResilientOps-Team/g2-padron`)
- **Puerto:** 8081
- **Endpoints principales (`/api/v1`):** `POST /importaciones`, `GET /ciudadanos/{id}`,
  `GET /ciudadanos?dni=`, `GET /productores?cultivo=&region=`, `GET /calidad-datos`

Reemplaza a `service-a`. Ver la arquitectura en
[docs/proyecto/02-arquitectura-y-estandares.md](../../docs/proyecto/02-arquitectura-y-estandares.md).

## Estructura

```
padron-ciudadano/
├── src/
│   ├── domain/        # Reglas de negocio, sin dependencias de HTTP ni de BD
│   ├── application/   # Casos de uso que orquestan el dominio
│   └── api/           # Controladores REST y serialización
├── tests/             # Pruebas del servicio
├── api/               # openapi.yaml (contrato)
└── config/            # Configuración externalizada
```

El código, el `pom.xml`, el `Dockerfile` y el `openapi.yaml` los agrega G2.

## Calidad

Requisitos de calidad del padrón (PAD-01). El detalle, con la forma de medirlos y la tarea que
los verifica, está en
[requisitos-servicios/g2-padron-ciudadano.md](../../docs/criterios-calidad-costos/requisitos-servicios/g2-padron-ciudadano.md).

| Requisito | Umbral | Cómo se mide |
|-----------|--------|--------------|
| Cobertura de pruebas del servicio | **≥ 70 %** (≥ 80 % en `chassis/libs/java`) | JaCoCo en `mvn verify` |
| Latencia de las APIs | **p95 ≤ 300 ms** con 50 usuarios concurrentes | Gatling y el histograma `http_request_duration_seconds` |
| Duplicados con el mismo DNI | **0** | Regla de fusión del dominio, restricción única en la BD y `GET /api/v1/calidad-datos` |
| Motor de coincidencias caído | importación "pendiente", **0** respuestas 5xx | Timeout ≤ 2 s, 3 reintentos y circuit breaker |
| Calidad del dominio | mutation score **≥ 60 %** | PIT sobre `domain` |
| Dependencias | **0** vulnerabilidades altas (CVSS ≥ 7) | OWASP Dependency-Check |
| Análisis estático | **0** errores bloqueantes | Checkstyle, PMD y SpotBugs |
