# notificaciones

Campañas masivas: segmenta productores, encola un mensaje por destinatario y los workers
los envían (SMTP → Mailpit). Idea del video: *avisar a 300 000 productores de fresa en segundos*.

## Estructura (NOT-01)

```
src/
├── domain/           # Estados, errores y puertos
├── application/      # Casos de uso (stubs hasta NOT-02/03/05)
├── infrastructure/   # Configuración ATED_*
├── api/              # FastAPI
├── main.py           # API :8084
└── worker.py         # Proceso worker (consumo real en NOT-04)
api/
└── openapi.yaml      # Contrato v1 (revisión G5 · APP-03)
tests/
├── unit/
├── api/
└── contrato/
```

## Uso

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
uvicorn main:app --app-dir src --port 8084
python -m worker          # desde src/ o: PYTHONPATH=src python -m worker
```

## Endpoints

| Método | Ruta | Estado NOT-01 |
|--------|------|---------------|
| GET | `/health` | implementado |
| GET | `/ready` | implementado |
| POST | `/api/v1/campanas` | contrato listo · responde 501 |
| GET | `/api/v1/campanas/{id}` | contrato listo · responde 501 |

## Contrato (NOT-01)

El contrato v1 está en [`api/openapi.yaml`](api/openapi.yaml). G5 lo aprueba como consumidor
(`APP-03`). `tests/contrato/test_openapi.py` valida el YAML y que las operaciones coincidan
con la app.

## Roadmap del servicio

| ID | Qué falta |
|----|-----------|
| NOT-02 | Dominio de campaña con TDD (estados, avance, throughput, padrón mock) ✅ |
| NOT-03 | `POST /campanas` real + encolado |
| NOT-04 | Worker RabbitMQ → Mailpit + DLQ |
| NOT-05 | `GET /campanas/{id}` con métricas |
| NOT-06 | Pact consumidor del padrón |
| NOT-07 | Cliente padrón con circuit breaker |

### Dominio (NOT-02)

- `CriteriosSegmentacion` + `Campana` con máquina de estados
- `avance` ∈ [0, 1] y `mensajes_por_segundo`
- `PlanificarCampana` consulta el puerto `ClientePadron` (mockeable en tests)

## Calidad

| Requisito | Umbral | Cómo se mide |
|-----------|--------|--------------|
| Cobertura | ≥ 70 % | `pytest` (`--cov-fail-under=70`) |
| Entrega de campaña | 99 % < 60 s | Locust / experimentación (EVT-17) |
