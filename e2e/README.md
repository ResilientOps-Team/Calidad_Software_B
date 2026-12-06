# Suite E2E · CU-01 → CU-06 (PLT-16)

Escenarios BDD de punta a punta (Behave, en español) que recorren los casos de uso contra el
sistema levantado con `deploy/docker-compose.yml`, siempre a través del gateway.

## Ejecutar

```bash
make e2e                           # levanta el compose, espera a que esté sano y corre la suite
make e2e-solo                      # solo la suite, con el compose ya levantado
bash e2e/correr.sh --tags=@cu-04   # un caso de uso (sirve también en Windows sin make)
```

`correr.sh` crea `e2e/.venv` con Behave la primera vez. Los resultados JUnit quedan en
`e2e/reportes/`.

## Ejecución nocturna (PLT-22)

[`e2e-nocturno.yml`](../.github/workflows/e2e-nocturno.yml) corre la suite **cada noche a la
01:17 (hora de Lima)** contra el compose completo en GitHub Actions:

1. Activa el perfil de cada componente que ya tiene `Dockerfile` (aunque su grupo no haya
   quitado aún el perfil del compose).
2. Levanta el sistema, espera a que `deploy/scripts/verificar-salud.sh` responda 200 y corre la
   suite.
3. Publica un resumen por característica en la ejecución y guarda como artefacto
   (`e2e-reportes-N`, 14 días) los JUnit y los logs de cada contenedor.

También corre en los PRs que cambian `e2e/` o el workflow, y se puede lanzar a mano desde
**Actions → E2E · Nocturno → Run workflow**.

| Variable | Por defecto | Para qué |
|----------|-------------|----------|
| `ATED_E2E_URL` | `http://localhost:8080` | URL del gateway |
| `ATED_E2E_HOST` | `localhost` | Host donde se consulta el `/health` de cada servicio |
| `ATED_E2E_ESPERA` | `120` | Segundos máximos de espera al gateway |

## Escenarios

| Archivo | Caso de uso | Responsable | Se ejecuta cuando está levantado |
|---------|-------------|-------------|----------------------------------|
| `cu-01-importar-csv.feature` | Importar un CSV de un ministerio | G2 + G3 | padrón y motor |
| `cu-02-consultar-ciudadano.feature` | Consultar a un ciudadano y sus fuentes | G2 + G5 | padrón y motor |
| `cu-03-calidad-datos.feature` | Reporte de calidad de datos | G2 + G3 | padrón y motor |
| `cu-04-registrar-atencion.feature` | Registrar una atención y ver sus derivados | G4 | eventos |
| `cu-05-indicadores.feature` | Indicadores por región, provincia y distrito | G4 + G5 | eventos |
| `cu-06-campana.feature` | Lanzar una campaña y ver su avance | G4 + G2 | notificaciones y padrón |
| `seguridad.feature` | Sin token → 401 en las APIs | G1 | autenticación del gateway (PLT-15) |

**Los escenarios se saltan solos** si falta un servicio: cada característica lleva etiquetas
`@requiere-<servicio>` (`padron`, `motor`, `eventos`, `notificaciones`, `tablero`,
`autenticacion`) y el arnés consulta el `/health` de cada servicio antes de empezar. El
resumen dice qué se saltó y por qué. Cuando un grupo suma su servicio al compose, sus escenarios
empiezan a ejecutarse sin tocar nada.

CU-04, CU-05 y CU-06 siguen los contratos OpenAPI de eventos y notificaciones. CU-01, CU-02 y
CU-03 son borradores hechos con la sección 2.2 de la arquitectura: **G2 los ajusta** a su
contrato cuando publique `services/padron-ciudadano/api/openapi.yaml`.

## Escribir escenarios sin Python

Los pasos de [`features/steps/http.py`](features/steps/http.py) son genéricos:

| Paso | Ejemplo |
|------|---------|
| Rol del usuario (pide un token de desarrollo) | `Dado que soy un usuario con rol "funcionario"` |
| Sin token | `Dado que no envío token` |
| Petición | `Cuando envío un GET a "/api/v1/eventos/{evento}"` |
| Petición con cuerpo JSON | `Cuando envío un POST a "/api/v1/eventos" con:` + bloque `"""` |
| Subir un archivo de `e2e/datos/` | `Cuando envío el archivo "minagri-muestra.csv" a "/api/v1/importaciones" en el campo "archivo"` |
| Esperar un proceso asíncrono | `Cuando espero hasta 60 segundos a que el campo "estado" de "/api/v1/campanas/{campana}" valga "completada"` |
| Código HTTP | `Entonces la respuesta tiene el código 201` |
| Valor de un campo | `Y el campo "derivados.region" vale "PUNO"` · `Y el campo "fallidos" vale 0` |
| Campo presente | `Y el campo "id" existe` |
| Tamaño de una lista | `Y el campo "fuentes" tiene al menos 1 elementos` |
| Elemento en una lista | `Y la lista "indicadores" tiene un elemento con "nombre" igual a "PUNO"` |
| Guardar un valor | `Y guardo el campo "id" como "evento"` → después se usa `{evento}` |
| Error estándar | `Y la respuesta es un problema RFC 9457` |
| Trazabilidad (en errores) | `Y la respuesta conserva el trace_id que envié` |

Los caminos usan puntos y números para listas (`indicadores.0.nombre`). Cada petición envía un
`traceparent` nuevo, así el mismo `trace_id` se puede buscar en los logs de todos los servicios.

Los datos de prueba están en [`datos/`](datos/) y son sintéticos.
