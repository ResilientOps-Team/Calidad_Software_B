# Estándar de descubrimiento de servicios

Los servicios se encuentran por su nombre DNS de Docker Compose. No se usan IPs fijas.

## Regla

La URL de otro servicio usa su nombre y su puerto:

```text
http://motor-coincidencias:8082
```

## Puertos de los servicios

| Servicio | Puerto |
|----------|:------:|
| gateway | 8080 |
| padron-ciudadano | 8081 |
| motor-coincidencias | 8082 |
| eventos-trazabilidad | 8083 |
| notificaciones | 8084 |
| app-tablero | 8090 |

## Configuración

La URL de otro componente se recibe por variable de entorno (`ATED_MOTOR_URL`,
`ATED_PADRON_URL`). La infraestructura también se usa por nombre: `haproxy:26257`,
`rabbitmq:5672` y `mailpit:1025` (`deploy/README.md`).