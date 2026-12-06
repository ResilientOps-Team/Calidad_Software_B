# ADR 0006: Contratos OpenAPI primero (contract-first)

- Estado: Propuesta
- Fecha: 2026-12-06

## Contexto
Los grupos dependen de las APIs de otros y no deben bloquearse entre sí.

## Decisión
Cada servicio diseña su contrato OpenAPI 3 en `services/<servicio>/api/openapi.yaml` antes de
implementar. El proveedor lo publica primero y el consumidor trabaja contra un mock.

## Consecuencias
- Los equipos pueden avanzar en paralelo.
- Un cambio de API obliga a actualizar el contrato y verificar los pacts (Definition of Done).
- La verificación de contratos en CI queda para PLT-17.