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
