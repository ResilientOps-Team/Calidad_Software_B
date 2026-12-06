# ADR 0001: Monorepo con patrón Microservice Chassis

- Estado: Propuesta
- Fecha: 2026-12-06

## Contexto
Cinco grupos construyen en un solo repositorio una plataforma de 5 componentes en cuatro stacks.
El video base critica que cada entidad del Estado invente su propio "enchufe".

## Decisión
Usar un monorepo con el patrón Microservice Chassis: los estándares se definen una sola vez en
`chassis/`, cada stack los implementa en `chassis/libs/<stack>` y una prueba de conformidad en
`chassis/tests/` comprueba cada servicio.

## Consecuencias
- Todos los servicios comparten estándares, flujo de trabajo y CI.
- `CODEOWNERS` asigna cada carpeta a un equipo.
- Un defecto en el chasis afecta a todos los servicios (factor ×3 en el registro de defectos).