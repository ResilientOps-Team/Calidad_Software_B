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

Creado desde `service-template`. El código, el `pubspec.yaml` y el `Dockerfile` los agrega G5.
