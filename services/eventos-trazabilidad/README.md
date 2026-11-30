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
uvicorn main:app --app-dir src --port 8083
```

## Endpoints

| Método | Ruta |
|--------|------|
| GET | `/health` |
| GET | `/ready` |
| POST | `/api/v1/eventos` |
| GET | `/api/v1/eventos/{id}` |
