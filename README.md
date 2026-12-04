# Calidad_Software_B

Estructura basada en el patrón **Microservice Chassis**
(https://microservices.io/patterns/microservice-chassis.html).

Un *chassis* es un framework base reutilizable por todos los microservicios. Contiene
la lógica de construcción y la solución a los aspectos transversales (*cross-cutting
concerns*), de modo que cada servicio se centra solo en su lógica de negocio.

```
.
├── chassis/                       # Framework base compartido por todos los servicios
│   ├── build-logic/               # Lógica reutilizable de build, test y empaquetado
│   │   ├── docker/                # Imágenes Docker base / empaquetado para producción
│   │   └── ci/                    # Pipelines de integración continua
│   ├── cross-cutting/             # Aspectos transversales
│   │   ├── security/              # Seguridad (p. ej. tokens de acceso en APIs REST)
│   │   ├── config/                # Configuración externalizada (credenciales, URLs de BD/brokers)
│   │   ├── logging/               # Configuración de logs
│   │   ├── health-check/          # Endpoint de salud para monitoreo
│   │   ├── metrics/               # Métricas
│   │   ├── tracing/               # Trazabilidad distribuida (ID único por petición)
│   │   ├── service-discovery/     # Registro y descubrimiento de servicios
│   │   └── circuit-breaker/       # Tolerancia a fallos parciales
│   ├── infrastructure/            # Código repetitivo específico de tecnología
│   │   ├── database/              # Pools de conexión, acceso a BD
│   │   ├── messaging/             # Integración con brokers de mensajería
│   │   └── http/                  # Procesamiento de peticiones HTTP
│   ├── libs/                      # Implementación del estándar por stack
│   │   ├── java/                  # G2
│   │   ├── cpp/                   # G3
│   │   ├── python/                # G4
│   │   └── dart/                  # G5
│   └── tests/                     # Prueba de conformidad contra cada servicio
├── service-template/              # Plantilla para crear nuevos servicios usando el chassis
│   ├── src/{api,application,domain}
│   ├── config/
│   └── tests/
├── services/                      # Microservicios concretos (dependen del chassis)
│   ├── padron-ciudadano/          # G2 · Java / Spring Boot
│   ├── motor-coincidencias/       # G3 · C++
│   ├── eventos-trazabilidad/      # G4 · Python / FastAPI
│   ├── notificaciones/            # G4 · Python / FastAPI
│   └── app-tablero/               # G5 · Flutter web
│       └── (cada uno con src/{api,application,domain}, api/, config/, tests/, README.md)
├── e2e/                           # Escenarios BDD end-to-end entre servicios
├── deploy/                        # Despliegue de todo el sistema
│   ├── database/                  # Cluster de 3 nodos + HAProxy
│   └── observability/             # Prometheus, Grafana, reglas de SLO
├── data/
│   ├── generador/                 # Script de datos sintéticos
│   └── ubigeo/                    # Catálogo INEI (público)
└── docs/                          # Documentación del proyecto
    ├── adr/                         # Decisiones de arquitectura
    ├── criterios-calidad-costos/    # Criterios de calidad, defectos, costos e indicadores
    ├── postmortems/                 # Postmortems sin culpa
    └── proyecto/                    # Tema, arquitectura, equipos, plan y tareas del proyecto final
```

## Proyecto final

**ATED-Perú** — Acelerador Transversal, Escalable y Distribuido para el Estado Peruano.
Ver el plan completo en [docs/proyecto/](docs/proyecto/README.md).

> Los archivos `.gitkeep` solo existen para que Git versione las carpetas vacías.
