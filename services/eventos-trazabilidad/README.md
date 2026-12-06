# eventos-trazabilidad

Recibe un evento mínimo (`tipo`, `medicamento`, `profesional_id`, `especialidad`, `lat`, `lon`,
`timestamp`) y deriva datos útiles: ubigeo, región, turno, semana epidemiológica, etc.

## Estructura

```
src/
├── domain/           # Entidades, reglas y puertos
├── application/      # Casos de uso
├── infrastructure/   # Configuración y repositorio
├── api/              # FastAPI
└── main.py
tests/
├── unit/
└── api/
```

## Uso

```bash
python -m venv .venv
pip install -e ".[dev]"
pytest
behave          # escenarios BDD en features/
uvicorn main:app --app-dir src --port 8083
```

## Datos derivados (EVT-04 / EVT-06)

| Dato | Regla | Código |
|------|-------|--------|
| `ubigeo` | Centroide de distrito más cercano (haversine). Fuera del Perú → `null` | `domain/geolocalizacion.py` |
| `distrito`, `provincia`, `region` | Código INEI `DDPPdd` resuelto en el catálogo | `domain/ubigeo.py` |
| `macro_region` | Norte / centro / sur según el departamento (nodos de la BD) | `domain/ubigeo.py` |
| `fecha_local`, `hora_local` | Timestamp convertido a hora de Perú (UTC-5, sin horario de verano) | `domain/calendario.py` |
| `dia_semana`, `es_fin_de_semana` | Día en español; sábado y domingo son fin de semana | `domain/calendario.py` |
| `turno` | Mañana 07–13, tarde 13–19, noche 19–07 | `domain/calendario.py` |
| `es_feriado` | Feriados nacionales fijos + Jueves y Viernes Santo (Pascua calculada) | `domain/calendario.py` |
| `semana_epidemiologica`, `anio_epidemiologico` | Semanas domingo–sábado; la semana 1 contiene el 4 de enero (MINSA/CDC) | `domain/calendario.py` |
| `mes`, `trimestre` | De la fecha local | `domain/calendario.py` |

> **Limitación conocida:** el catálogo de `infrastructure/catalogo_inei.py` es una semilla con
> las 25 capitales departamentales y algunos distritos; un evento se asigna a la capital más
> cercana. Con el catálogo completo de DAT-02 (y sus límites distritales) mejora la precisión
> sin cambiar el dominio, que depende del puerto `Geolocalizador`.

## Endpoints

| Método | Ruta |
|--------|------|
| GET | `/health` |
| GET | `/ready` |
| POST | `/api/v1/eventos` |
| GET | `/api/v1/eventos/{id}` |
| GET | `/api/v1/indicadores?nivel=region\|provincia\|distrito&desde=AAAA-MM-DD` |

## Contrato (EVT-03)

El contrato v1 está en [`api/openapi.yaml`](api/openapi.yaml) (OpenAPI 3.1): esquemas de
entrada y respuesta, los 22 datos derivados, errores RFC 9457, cabecera `traceparent` y
seguridad `bearerAuth` en `/api/v1/*`. Los consumidores (G5, tablero) lo revisan en el PR.

`tests/contrato/test_openapi.py` falla si el contrato y el código divergen: valida el YAML,
compara las operaciones con las de la app, comprueba los enums contra el dominio y valida
las respuestas reales (éxito y errores) contra los esquemas del contrato.

## Calidad (EVT-01)

Requisitos completos, con su forma de medición y la tarea que los verifica:
[g4-eventos-notificaciones.md](../../docs/criterios-calidad-costos/requisitos-servicios/g4-eventos-notificaciones.md).

| ID | Requisito | Umbral | Se verifica con |
|----|-----------|--------|-----------------|
| RNF-EVT-01 | Cobertura de pruebas | ≥ 70 % | `pytest` (`--cov-fail-under=70`) |
| RNF-EVT-02 | Latencia de `/api/v1/*` | p95 ≤ 300 ms | `pytest -m rendimiento` (humo); Locust (EVT-17) |
| RNF-EVT-03 | Datos derivados por evento | ≥ 20 | `tests/api/test_api.py` |
| RNF-EVT-04 | `trace_id` en respuestas, logs y mensajes | 100 % | `tests/api`; EVT-05, EVT-10 |
| RNF-EVT-05 | Errores RFC 9457 con `trace_id` | 100 % de 4xx/5xx | `tests/api`, `tests/contrato` |
| RNF-EVT-06 | `GET /health` | 200 en < 200 ms | `tests/api`, `HEALTHCHECK` |
| RNF-EVT-07 | Dominio: mutation score / tipado | ≥ 60 % / `mypy --strict` | mutmut (EVT-15), `mypy` |
| RNF-EVT-08 | Contrato = implementación | 0 diferencias | `tests/contrato` |

```bash
pytest -m rendimiento --no-cov   # humo de latencia (en proceso, sin red)
pytest tests/contrato            # contrato OpenAPI
```
