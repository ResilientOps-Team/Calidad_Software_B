# Experimento de escalabilidad de notificaciones (EVT-17)

Mide cuántos mensajes por segundo envía una campaña con **1, 3 y 5 workers**. Criterio de
aceptación del issue: gráfico de mensajes/s contra réplicas.

![Mensajes/s vs. workers](resultados/escalabilidad.svg)

## Resultado

500 mensajes por campaña, 50 ms simulados por envío, 3 repeticiones por configuración.

| Workers | Mensajes/s (media) | Mín – máx | Escalado lineal ideal | Eficiencia |
|--------:|-------------------:|----------:|----------------------:|-----------:|
| 1 | 15,3 | 15,2 – 15,3 | 15,3 | 100 % |
| 3 | 45,3 | 45,1 – 45,4 | 45,7 | 99 % |
| 5 | 73,8 | 72,7 – 74,4 | 76,2 | 97 % |

Con 5 workers se envía 4,8 veces más que con 1. Las 9 campañas se completaron sin fallos.
Datos: [`resultados/escalabilidad.csv`](resultados/escalabilidad.csv) (resumen) y
[`resultados/escalabilidad-medidas.csv`](resultados/escalabilidad-medidas.csv) (las 9 medidas).

- El «escalado lineal ideal» se calcula desde la medida de 1 worker; no es un máximo teórico.
- Un worker no llega a 20 mensajes/s (1 / 50 ms) porque cada mensaje además cuesta unos 12 ms de
  ida y vuelta a RabbitMQ para consumirlo (medido con un perfil por pasos). Suman ≈ 62 ms; lo
  medido es 66 ms por mensaje (1 / 15,25 mensajes/s).
- La eficiencia baja un poco con 5 workers, pero no se estudió por qué ni dónde está el tope.

## Cómo se hizo

Todo en una sola máquina (Windows 11, 16 CPU lógicas, Docker Desktop):

- **API y workers como procesos distintos.** Cada worker es `python -m worker`, y la campaña se
  crea desde el propio corredor con el mismo caso de uso que usa `POST /campanas`.
- **RabbitMQ 3.13 y CockroachDB 24.2.5 reales**, de un solo nodo (no el clúster de 3 nodos del
  `docker-compose`), con la cola y las campañas compartidas por todos los procesos.
- **SMTP en memoria con 50 ms de latencia** (`ATED_SMTP_LATENCIA_MS`). **No se envió ningún
  correo real**: un SMTP real o Mailpit tendría otra latencia y otro límite.
- **Mensajes/s** = destinatarios / (`finalizada_en` − `iniciada_en`) de la propia campaña, sin
  contar el arranque de Python ni el encolado.
- Cada corrida arranca sus workers, espera a que respondan y exige la cola vacía al empezar.

## Cómo repetirlo

Desde `services/notificaciones`, con Docker y las dependencias (`pip install -e ".[dev]"`):

```bash
docker run -d --name exp-rabbit -p 5672:5672 \
  -e RABBITMQ_DEFAULT_USER=ated -e RABBITMQ_DEFAULT_PASS=ated-dev rabbitmq:3.13-management-alpine
docker run -d --name exp-crdb -p 26257:26257 \
  cockroachdb/cockroach:v24.2.5 start-single-node --insecure --listen-addr=:26257
docker exec exp-crdb ./cockroach sql --insecure -e \
  "CREATE DATABASE notificaciones; CREATE USER notificaciones; \
   GRANT ALL ON DATABASE notificaciones TO notificaciones; \
   GRANT ALL ON SCHEMA notificaciones.public TO notificaciones;"

python -m carga.escalabilidad --workers 1 3 5 --repeticiones 3 --mensajes 500 --latencia-ms 50
```

Escribe `carga/resultados/escalabilidad.{csv,svg}` y `escalabilidad-medidas.csv`.

## Advertencias

- **Reloj de Docker Desktop.** Si la hora de la máquina virtual de Docker se desfasa de la del
  equipo, CockroachDB falla con `remote wall time is too far ahead` o, si se amplía
  `--max-offset`, cada lectura de una fila recién escrita espera y reintenta (cientos de ms). Una
  primera corrida con `--max-offset=5s` dio 4,4 mensajes/s con 1 worker, un resultado falso.
  Estas cifras salieron tras ajustar el reloj de la VM (`docker run --rm --privileged alpine date
  -s @<epoch>`) y usar CockroachDB con su configuración por defecto. Si el experimento da cifras
  extrañamente bajas, compruebe el reloj antes que el código.
- **Sin repetirlo en otra máquina ni en el clúster completo.** Los valores absolutos no sirven
  para dimensionar producción; lo que muestra es que reparto de la cola y volcado de conteos no
  introducen un cuello de botella apreciable hasta 5 workers en este montaje.
- **Más allá de 5 workers no se midió.**
