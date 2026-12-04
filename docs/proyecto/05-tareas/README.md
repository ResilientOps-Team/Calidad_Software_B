# 5. Tareas por grupo

| Grupo | Archivo | Prefijo |
|-------|---------|:-------:|
| G1 · Plataforma y DevOps | [g1-plataforma.md](g1-plataforma.md) | `PLT` |
| G2 · Padrón Único (Java) | [g2-padron-ciudadano.md](g2-padron-ciudadano.md) | `PAD` |
| G3 · Motor de Coincidencias (C++) | [g3-motor-coincidencias.md](g3-motor-coincidencias.md) | `MOT` |
| G4 · Eventos y Notificaciones (Python) | [g4-eventos-notificaciones.md](g4-eventos-notificaciones.md) | `EVT` / `NOT` |
| G5 · Tablero de Control (Flutter) | [g5-app-tablero.md](g5-app-tablero.md) | `APP` |

## Cómo usar este backlog

1. Cada fila se convierte en un **issue** de GitHub con el ID en el título, p. ej.
   `[MOT-04] Endpoint POST /comparar`.
2. Etiquetas: `grupo:gN`, `modulo:N`, `tipo:feat|test|ci|docs|refactor|deuda`.
3. El issue se asigna a **una persona** (para la evaluación individual) y se cierra desde el PR con
   `Closes #NN`.
4. La columna *Depende de* indica qué debe estar listo antes; si una dependencia se retrasa, se
   trabaja contra el *mock* del contrato OpenAPI.
5. Las tareas marcadas con ⭐ son las que se muestran en la sustentación.

## Hitos de integración entre grupos

Fechas en semanas del ciclo. Si un hito se retrasa, se avisa en el comité de calidad.

| Semana | Hito | Responsables |
|:------:|------|--------------|
| 2 | Esqueletos de los 5 componentes creados y `main` protegida | G1 + todos |
| 3 | Contratos OpenAPI v1 aprobados por los consumidores | G2, G3, G4 |
| 5 | Librerías del chasis en los 4 stacks pasan la prueba de conformidad | Todos |
| 6 | `docker compose up` levanta todo el sistema con BD de 3 nodos | G1 |
| 7 | Flujo E2E CU-01 → CU-06 en verde | Todos |
| 9 | Pipeline completo con quality gates y releases | G1 + todos |
| 11 | Quality gate de SonarCloud en verde en todos los servicios | Todos |
| 13 | SLOs medidos y ensayo de caída del nodo centro | G1 + todos |
| 14 | `v1.0.0`, postmortem y ensayo final de la sustentación | Todos |
