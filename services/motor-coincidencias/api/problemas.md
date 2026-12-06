# Tipos de problema del motor de coincidencias

Los errores del motor siguen [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html)
(*Problem Details*) con `Content-Type: application/problem+json` y el miembro `trace_id`
(trace-id W3C de la petición). El contrato completo está en [`openapi.yaml`](openapi.yaml).

El cliente identifica el problema por `type`, no por `title` ni por `detail`.

## `validacion`

`type: https://github.com/ResilientOps-Team/Calidad_Software_B/blob/main/services/motor-coincidencias/api/problemas.md#validacion`

**Código:** 422 Unprocessable Content.

**Cuándo:** el cuerpo es JSON válido, pero no cumple el contrato. Por ejemplo:

- falta un campo obligatorio, sobra un campo desconocido o un tipo no coincide;
- se supera un límite (10 000 registros por lote, 100 caracteres por nombre);
- `umbral` fuera de [0.85, 1];
- `fecha_nacimiento` con formato distinto de `AAAA-MM-DD`, inexistente en el calendario
  (`1990-02-30`) o cadena vacía;
- `id` con caracteres fuera de `[A-Za-z0-9._-]` o repetido dentro del lote;
- un nombre que queda vacío al normalizarlo (solo espacios);
- una clave repetida dentro de un objeto, p. ej. dos `nombres` en el mismo registro: el JSON
  no dice cuál vale ([RFC 8259 §4](https://www.rfc-editor.org/rfc/rfc8259#section-4)) e
  [I-JSON](https://www.rfc-editor.org/rfc/rfc7493#section-2.3) lo prohíbe. El puntero señala la
  segunda;
- un número que no cabe en un `double`, p. ej. `1e400`;
- un cuerpo que anida más de 8 niveles o tiene más de 100 000 valores (puntero `#`). Ninguna
  petición válida se acerca: un lote de 10 000 registros anida 3 niveles y tiene unos 60 000.

**Todo o nada:** si un solo registro es inválido, se rechaza la petición completa. Ningún
registro se procesa.

**Miembro `errors`:** lista de hasta 100 errores. Cada uno tiene:

| Miembro | Contenido |
|---------|-----------|
| `pointer` | [JSON Pointer](https://www.rfc-editor.org/rfc/rfc6901.html) en forma de fragmento URI a la parte de la petición que falla, p. ej. `#/registros/1532/fecha_nacimiento` |
| `detail` | Explicación para corregir el dato |

Si hay más de 100 errores, se devuelven los 100 primeros; `detail` del problema indica el total.

**Orden:** los elementos de un arreglo, por índice; dentro de un objeto, sus campos en el orden
del contrato (en `/agrupar`, `umbral` antes que `registros`) y después los que sobran. Cada campo
da como mucho un error, el primero que encuentra (p. ej. un nombre vacío no avisa además de que
queda vacío al normalizarlo). El mismo cuerpo produce siempre la misma lista.

```json
{
  "type": "https://github.com/ResilientOps-Team/Calidad_Software_B/blob/main/services/motor-coincidencias/api/problemas.md#validacion",
  "title": "Validación fallida",
  "status": 422,
  "detail": "2 errores en la petición",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "errors": [
    { "pointer": "#/umbral", "detail": "debe estar entre 0.85 y 1" },
    { "pointer": "#/registros/3/id", "detail": "id repetido en el lote: MINSA-000123" }
  ]
}
```

**¿Reintentar?** No. Con la misma entrada se obtiene el mismo error.

## Errores sin tipo propio (`about:blank`)

En estos casos el código HTTP ya lo explica todo: `type` es `about:blank` y `title` es la frase
estándar del código.

| Código | `title` | Cuándo | ¿Reintentar? |
|:------:|---------|--------|:------------:|
| 400 | Bad Request | El cuerpo no es JSON (sintaxis rota o UTF-8 inválido) | No |
| 413 | Content Too Large | El cuerpo supera 16 MiB | No |
| 415 | Unsupported Media Type | `Content-Type` distinto de `application/json` | No |
| 500 | Internal Server Error | Fallo interno; informar el `trace_id` | No |
| 503 | Service Unavailable | Sobrecarga; esperar lo que indique `Retry-After` | Sí |
| otros | Frase del código (p. ej. Not Found) | Ruta o método inexistente | No |
