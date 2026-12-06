# Estándar de configuración

La configuración de cada servicio se lee solo de variables de entorno, con el prefijo `ATED_`
(12-factor).

## Reglas

- Solo variables de entorno con prefijo `ATED_`.
- El archivo `.env.example` está versionado en el repositorio.
- El archivo `.env` nunca se sube (`CONTRIBUTING.md`).

## Variables en uso

Definidas en `deploy/docker-compose.yml` y `deploy/.env.example`:

| Variable | Contenido |
|----------|-----------|
| `ATED_SERVICE_NAME` | Nombre del servicio |
| `ATED_NODO` | Nodo donde corre (p. ej. `centro`) |
| `ATED_PORT` | Puerto en el que escucha |
| `ATED_DB_HOST`, `ATED_DB_PORT`, `ATED_DB_NAME`, `ATED_DB_USER` | Conexión a la base de datos |
| `ATED_RABBITMQ_URL`, `ATED_RABBITMQ_USER`, `ATED_RABBITMQ_PASSWORD` | Broker de mensajes |
| `ATED_SMTP_HOST`, `ATED_SMTP_PORT` | Servidor de correo |
| `ATED_MOTOR_URL`, `ATED_PADRON_URL`, `ATED_GATEWAY_URL` | URL de otros componentes |
| `ATED_WORKERS` | Réplicas del worker de notificaciones |

Cada componente usa solo las que necesita.

## Qué se externaliza

Las credenciales y las URLs de la base de datos y de los brokers (`README.md`, carpeta
`config/`).

## Requisitos relacionados

Sin secretos en el código: ver el estándar de seguridad (RNF-SEG-02).