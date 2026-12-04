# Proyecto final · ATED-Perú

**Acelerador Transversal, Escalable y Distribuido para el Estado Peruano** (nombre provisional).

Proyecto único del curso de Calidad de Software, construido entre todos los grupos sobre este
repositorio. El producto es una plataforma de microservicios en cuatro stacks; lo que se evalúa
es el **pipeline de calidad end-to-end** que lo rodea: pruebas, CI/CD, análisis estático,
seguridad, observabilidad y procesos, con evidencia de progreso real en GitHub y una
sustentación en vivo.

| # | Documento | Para qué sirve |
|---|-----------|----------------|
| 1 | [Tema y alcance](01-tema-y-alcance.md) | Qué problema del video resolvemos y qué entra (y qué no) |
| 2 | [Arquitectura y estándares](02-arquitectura-y-estandares.md) | Servicios, stacks, despliegue en 3 nodos y el "enchufe estándar" que todos deben cumplir |
| 3 | [Organización de equipos](03-organizacion-de-equipos.md) | Grupos, responsabilidades, CODEOWNERS y reglas de colaboración |
| 4 | [Plan por módulos](04-plan-por-modulos.md) | Qué entrega cada grupo en cada módulo del temario |
| 5 | [Tareas por grupo](05-tareas/README.md) | Backlog detallado con IDs, dependencias y criterios de aceptación |
| 6 | [Sustentación y evidencias](06-sustentacion-y-evidencias.md) | Guion de la demo en vivo y cómo demostramos progreso real |

Seguimiento: [tablero Kanban](https://github.com/orgs/ResilientOps-Team/projects/1) ·
avance por grupo en [avance/](avance/g1-plataforma.md).

Documentación previa relacionada: [Módulo 1 · Criterios, defectos y costos de calidad](../criterios-calidad-costos/README.md).

```mermaid
flowchart LR
    V[Video: el Estado necesita un<br/>acelerador transversal,<br/>escalable y distribuido] --> T[Tema: ATED-Perú]
    T --> A[Arquitectura:<br/>microservicios + chasis<br/>+ datos en 3 nodos]
    A --> E[5 grupos,<br/>1 repositorio]
    E --> P[Pipeline de calidad<br/>módulos 1–8]
    P --> S[Sustentación en vivo:<br/>"se cae Lima y todo sigue"]
```
