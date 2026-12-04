# Estándar de errores

Toda respuesta de error de la API usa el formato *Problem Details* (RFC 9457), con el mismo
cuerpo en todos los servicios. Así el cliente maneja los errores igual sin importar qué
servicio los devuelva.

## Campos obligatorios

| Campo | Contenido |
|-------|-----------|
| `type` | URI que identifica el tipo de error |
| `title` | Resumen corto del error, igual para todos los errores del mismo tipo |
| `status` | Código HTTP de la respuesta |
| `detail` | Explicación de lo que pasó en esta petición |
| `trace_id` | Identificador de traza de la petición (ver estándar de trazabilidad) |

## Ejemplo

```json
{
  "type": "https://ated.pe/errores/ciudadano-no-encontrado",
  "title": "Ciudadano no encontrado",
  "status": 404,
  "detail": "No existe un ciudadano con el documento indicado.",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736"
}
```

## Reglas

- El `status` del cuerpo coincide con el código HTTP de la respuesta.
- El `Content-Type` es `application/problem+json`.
- `detail` no incluye datos personales, trazas de pila ni detalles internos.
- El mismo `trace_id` aparece en los logs de esa petición.

## Verificación

La prueba de conformidad (`chassis/tests/`, PLT-11) provoca un error y comprueba que la
respuesta sea JSON válido y tenga los cinco campos.