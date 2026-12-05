# App Tablero

Aplicación Flutter 3 (web) · Dart con el tablero de control del sistema: indicadores, padrón,
campañas y estado de los nodos de la base de datos. Consume las APIs a través del gateway.

- **Responsable:** G5 (`@ResilientOps-Team/g5-tablero`)
- **Puerto:** 8090
- **APIs:** no expone endpoints propios; consume `/api/v1/*` del gateway (puerto 8080)

Ver la arquitectura en
[docs/proyecto/02-arquitectura-y-estandares.md](../../docs/proyecto/02-arquitectura-y-estandares.md).

## Estructura

```
app-tablero/
├── src/
│   ├── domain/        # Modelos y reglas de presentación, sin dependencias de UI
│   ├── application/   # Estado y casos de uso de la app
│   └── api/           # Clientes HTTP del gateway
├── tests/             # Pruebas de la app
├── api/               # Contratos que consume (referencia)
└── config/            # Configuración externalizada (URL del gateway, etc.)
```

## Calidad

Requisitos de calidad de la app (APP-01): [g5-app-tablero.md](../../docs/criterios-calidad-costos/requisitos-servicios/g5-app-tablero.md).

| Umbral | Valor |
|--------|-------|
| Cobertura de pruebas | ≥ 70 % (≥ 80 % en `chassis/libs/dart`) |
| Análisis estático | 0 issues de `dart analyze` con `very_good_analysis` |
| Tiempo de carga inicial | < 3 s hasta el primer frame |

Creado desde `service-template`. El código, el `pubspec.yaml` y el `Dockerfile` los agrega G5.
