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
