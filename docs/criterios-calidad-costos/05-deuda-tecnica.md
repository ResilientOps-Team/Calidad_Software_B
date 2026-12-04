# 5. Deuda técnica

La deuda técnica es el costo futuro de un atajo tomado hoy. Se registra como issue con la
plantilla **Deuda técnica** (etiqueta `tipo:deuda`) y se revisa en el comité de calidad semanal.

## Origen (cuadrante de Fowler)

| | Prudente | Imprudente |
|---|---|---|
| **Deliberada** | "Lo entregamos así por el plazo y lo pagamos en la siguiente iteración" | "No hay tiempo para pruebas" |
| **Accidental** | "Ahora sabemos cómo debió diseñarse" | "No sabíamos que eso era un problema" |

## Tipos

Código · Pruebas · Arquitectura · Infraestructura / CI · Documentación · Dependencias.

## Medición

| Medida | Fuente | Desde |
|--------|--------|:-----:|
| Esfuerzo de remediación estimado (horas) | Issue `tipo:deuda` | M1 |
| Deuda técnica (min) y *debt ratio* (SQALE) | SonarCloud | M6 |
| Code smells, duplicación, complejidad ciclomática > 10 | SonarCloud / linters | M6 |
| Cobertura bajo el umbral | Reporte de cobertura en CI | M3 |
| Dependencias con vulnerabilidades o desactualizadas | Dependabot / Trivy | M7 |

## Priorización

`prioridad = impacto (1–5) / esfuerzo (horas)`, ajustada por alcance como en el
[registro de defectos](02-registro-y-clasificacion-de-defectos.md): ×3 si afecta al chasis,
×2 a la plantilla, ×1 a un servicio.

| Prioridad | Regla |
|-----------|-------|
| Pagar ya | Afecta al chasis, a la seguridad o bloquea a otro grupo |
| Próxima iteración | Prioridad en el tercio superior del registro |
| Aceptada | Se documenta el motivo y se revisa al cierre del módulo |

Regla del equipo: cada módulo se dedica al menos **un 15 % del esfuerzo** a pagar deuda, y la deuda
total (Sonar) no debe crecer entre dos módulos consecutivos.

Registro: [plantillas/deuda-tecnica.csv](plantillas/deuda-tecnica.csv).
