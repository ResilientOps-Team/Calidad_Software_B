# ADR 0003: CockroachDB de 3 nodos como base de datos distribuida

- Estado: Propuesta
- Fecha: 2026-12-06

## Contexto
El sistema debe seguir funcionando si cae el nodo centro ("Lima"). La alternativa considerada
fue YugabyteDB (decisión D-03 de `01-tema-y-alcance.md`).

## Decisión
Usar CockroachDB con tres nodos (`nodo-norte`, `nodo-centro`, `nodo-sur`) y factor de
replicación 3, detrás de HAProxy. Cada servicio con datos tiene su base lógica (`padron`,
`eventos`, `notificaciones`).

## Consecuencias
- Con 2 de 3 nodos se mantiene la mayoría; con 2 nodos caídos se pierde.
- Es compatible con el protocolo de PostgreSQL (JDBC y psycopg).
- Las migraciones se versionan con Flyway (Java) y Alembic (Python).
- Cada nodo usa unos 512 MB de RAM (`deploy/README.md`).
- El modo `--insecure` actual es solo para desarrollo local y la demo.
- Las bases, usuarios y replicación se configuran en PLT-14, aún pendiente.