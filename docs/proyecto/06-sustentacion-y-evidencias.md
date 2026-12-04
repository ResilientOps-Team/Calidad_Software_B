# 6. Sustentación y evidencias de progreso

## 6.1 Evidencias de progreso real

La evaluación se basa en progreso real, así que todo debe quedar trazado en GitHub. Nada de
"lo hicimos en local".

| Evidencia | Dónde se ve | Qué demuestra |
|-----------|-------------|---------------|
| Issues cerrados por persona y por milestone | GitHub Projects / Milestones | Reparto del trabajo y avance por módulo |
| PRs con revisión de CODEOWNER y de otros grupos | Pestaña *Pull requests* | Code review real y colaboración entre grupos |
| Commits rojo → verde → refactor | Historial de cada servicio | TDD aplicado, no solo pruebas al final |
| Ejecuciones de GitHub Actions | Pestaña *Actions* | Quality gates funcionando, fallos detectados y corregidos |
| Tendencia de cobertura, smells y deuda | SonarCloud (historial) | Mejora medible en el tiempo |
| Releases `vX.Y.Z` por servicio con CHANGELOG | Pestaña *Releases* | Versionado semántico y entrega continua |
| Registro de defectos y costos | `docs/criterios-calidad-costos/plantillas/*.csv` | Costo de la no-calidad calculado con datos reales |
| ADRs y postmortems | `docs/adr/`, `docs/postmortems/` | Decisiones razonadas y cultura sin culpa |

**Regla para todos:** cada integrante debe tener commits y al menos un PR revisado en cada módulo.

## 6.2 Guion de la demo en vivo (≈ 20 minutos)

| Min. | Bloque | Quién | Qué se muestra |
|:----:|--------|-------|----------------|
| 0–2 | El problema | Representante | 3 ideas del video: datos dispersos, la aspirina, la data en Lima frente al cinturón de fuego |
| 2–4 | Arquitectura y chasis | G1 | Diagrama; el "enchufe estándar" y la prueba de conformidad rechazando un servicio que no cumple |
| 4–7 | Datos dispersos → padrón único | G2 + G3 | Importar 3 CSV de "ministerios"; el mismo ciudadano escrito distinto queda fusionado; reporte de calidad de datos |
| 7–9 | La aspirina | G4 | Registrar una atención con 7 campos y obtener más de 20; verla en los indicadores regionales |
| 9–11 | Fresas para Japón | G4 + G5 | Lanzar la campaña; ver el contador avanzar; escalar de 1 a 5 workers en vivo y ver subir los mensajes/s |
| 11–14 | **Terremoto en Lima** | G1 + G5 | `docker stop nodo-centro` y matar una réplica: el tablero se pone en ámbar, las consultas siguen respondiendo, los SLOs se mantienen; luego se restaura |
| 14–17 | El pipeline | G1 + un integrante por grupo | Abrir un PR con un bug intencional → ver los quality gates fallar (tests, Sonar, sanitizers en C++) → corregir → merge → release automático |
| 17–19 | Calidad medida | Representantes de calidad | Indicadores del módulo 1 recalculados, tendencia de Sonar, deuda técnica pagada, postmortem |
| 19–20 | Cierre | Representante | Qué falta para escalar a un país (lo que el video llama "nivel 3") |

### Plan B

- Video grabado de la demo completa por si falla la red o el equipo.
- Imágenes ya descargadas (`docker compose pull` el día anterior).
- Datos sintéticos pregenerados en `data/`.

## 6.3 Checklist de cierre del curso

### Módulo 1 · Fundamentos
- [x] Criterios ISO/IEC 25010, requisitos, registro de defectos, costos e indicadores
- [ ] Registro de deuda técnica con priorización
- [ ] Branch protection y plantillas

### Módulo 2 · Git/GitHub
- [ ] CODEOWNERS, commitlint y `CONTRIBUTING.md`
- [ ] Contratos OpenAPI aprobados
- [ ] ADRs 0001–0007
- [ ] Conflicto de merge resuelto y documentado

### Módulo 3 · TDD
- [ ] Kata TDD en los 4 stacks con historial visible
- [ ] Cobertura ≥ 70 % por servicio y ≥ 80 % en el chasis
- [ ] Mocks/stubs en cada stack

### Módulo 4 · Integración, E2E y BDD
- [ ] Compose completo con BD de 3 nodos
- [ ] Pacts verificados
- [ ] BDD en Behave, CTest, `integration_test` y Cucumber-JVM
- [ ] Suite E2E CU-01 → CU-06 en verde

### Módulo 5 · CI/CD
- [ ] Pipelines por stack con quality gates obligatorios
- [ ] Releases semánticos automáticos e imágenes en GHCR

### Módulo 6 · Análisis estático
- [ ] Linters por stack en CI
- [ ] SonarCloud con quality gate en verde
- [ ] Refactorizaciones con métricas antes/después
- [ ] Mutation score ≥ 60 % en el dominio

### Módulo 7 · Producción
- [ ] 0 vulnerabilidades críticas/altas, SBOM publicado
- [ ] ASan/UBSan y Valgrind en verde
- [ ] Pruebas de carga y experimento de escalabilidad horizontal
- [ ] Logs estructurados con `trace_id` de punta a punta
- [ ] SLIs/SLOs en Grafana y en el tablero

### Módulo 8 · DevOps
- [ ] Definition of Done aplicada en todos los PRs
- [ ] Simulación de incidente ejecutada
- [ ] Postmortem sin culpa publicado
- [ ] `v1.0.0` publicada
