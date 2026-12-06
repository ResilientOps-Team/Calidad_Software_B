# Estándar de métricas

Todo servicio expone `GET /metrics` en formato de texto de Prometheus, sin autenticación.
Prometheus lo consulta periódicamente y con eso se arman los tableros y los SLOs.

## Métricas mínimas

| Métrica | Tipo | Qué mide |
|---------|------|----------|
| `http_requests_total` | contador | Peticiones HTTP atendidas |
| `http_request_duration_seconds` | histograma | Duración de cada petición, en segundos |

Ambas llevan tres etiquetas:

- `service`: nombre del servicio, igual al de su carpeta en `services/`.
- `route`: plantilla de la ruta (`/api/v1/ciudadanos/{id}`), no la URL con el id real.
  Una serie por cada id haría crecer la cardinalidad sin control. Las peticiones que no
  coinciden con ninguna ruta (404) llevan el valor fijo `desconocida`.
- `status`: código HTTP de la respuesta.

Los límites (`le`) del histograma incluyen `0.3` y `2`: el SLO es p95 ≤ 300 ms y el timeout de
las llamadas entre servicios es de 2 s.

## Ejemplo

```text
# TYPE http_requests_total counter
http_requests_total{service="padron-ciudadano",route="/api/v1/ciudadanos/{id}",status="200"} 1027
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{service="padron-ciudadano",route="/api/v1/ciudadanos/{id}",status="200",le="0.1"} 980
```

Las etiquetas no deben contener datos personales.

## Verificación

La prueba de conformidad (`chassis/tests/`, PLT-11) consulta `/metrics` y falla si falta
alguna de las dos métricas o alguna etiqueta, o si `http_request_duration_seconds` no está
declarada como histograma.

## Requisitos relacionados

La duración de las peticiones permite medir RNF-EFI-01 (latencia p95 ≤ 300 ms).