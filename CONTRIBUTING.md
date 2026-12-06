# Guía de contribución

Reglas de trabajo para todos los grupos de ATED-Perú. El plan completo está en
[docs/proyecto/](docs/proyecto/README.md).

## 1. Flujo de trabajo: GitHub Flow

1. Toma un issue del tablero Kanban y asígnatelo (máximo 2 en curso por persona).
2. Crea una rama desde `main` actualizado:
   ```bash
   git switch main && git pull
   git switch -c feat/padron-importacion-csv
   ```
3. Haz commits pequeños con Conventional Commits.
4. Abre un PR hacia `main` con la plantilla completa y `Closes #NN`.
5. Espera 1 aprobación y que la CI esté en verde. Nadie hace push directo a `main`.
6. Borra la rama después del merge.

Las ramas deben vivir **menos de 3 días**; si una tarea es más grande, divídela.

## 2. Nombres de ramas

`<tipo>/<componente>-<descripcion-corta>` en español y en minúsculas:

```
feat/padron-importacion-csv
fix/motor-jaro-winkler-cadenas-vacias
test/eventos-integracion-testcontainers
ci/plataforma-workflow-cpp
docs/adr-base-datos-distribuida
```

## 3. Conventional Commits

```
<tipo>(<ámbito>): <descripción en español, en minúscula y sin punto final>
```

| Tipo | Uso |
|------|-----|
| `feat` | Nueva funcionalidad |
| `fix` | Corrección de un defecto |
| `test` | Agregar o corregir pruebas |
| `refactor` | Cambio interno sin cambiar el comportamiento |
| `docs` | Documentación |
| `ci` | Workflows de GitHub Actions |
| `build` | Build, dependencias, Docker |
| `perf` | Mejora de rendimiento |
| `chore` | Mantenimiento que no encaja en lo anterior |

Ámbitos: `chasis`, `padron`, `motor`, `eventos`, `notificaciones`, `tablero`, `e2e`, `deploy`,
`docs`, `ci`, `plataforma`, `proyecto`.

Ejemplos:

```
feat(padron): agrega importación de CSV de MINAGRI
test(motor): agrega casos de apellidos compuestos
fix(eventos): corrige el turno para atenciones a medianoche
```

Un cambio incompatible se marca con `!` (`feat(padron)!: ...`) o con `BREAKING CHANGE:` en el cuerpo.
La CI valida el formato de los commits de cada PR.

En TDD, el historial debe mostrar el ciclo: `test(...)` (rojo) → `feat(...)` (verde) → `refactor(...)`.

## 4. Pull Requests

- Un PR = un propósito, idealmente menos de 400 líneas cambiadas.
- Requiere 1 aprobación de cualquier miembro de la organización (nadie aprueba su propio PR).
  `CODEOWNERS` pide revisión automáticamente al equipo dueño del área: lo recomendable es que
  apruebe alguien de ese equipo, pero no es obligatorio para hacer merge.
- En cambios a `chassis/`, `deploy/` o `.github/` se recomienda además la revisión de otro grupo.
- Revisa con respeto: comenta el código, no a la persona; propone alternativas.

## 5. Conflictos

1. Actualiza tu rama: `git fetch origin && git rebase origin/main`.
2. Resuelve el conflicto, ejecuta las pruebas y continúa: `git rebase --continue`.
3. Publica con `git push --force-with-lease` (nunca `--force` a secas, y nunca sobre `main`).
4. Si el conflicto involucra código de otro grupo, resuélvanlo en pareja con su CODEOWNER.

## 6. Reglas de calidad

- Cumple la [Definition of Done](docs/proyecto/04-plan-por-modulos.md#definition-of-done-común).
- Prohibido subir secretos (`.env`, tokens, contraseñas) o datos personales reales.
- Los defectos se registran con la plantilla **Defecto** y la deuda con la plantilla **Deuda técnica**.

## 7. Versionado y releases

Cada servicio tiene su propia versión semántica (ADR 0007), calculada por
[release-please](https://github.com/googleapis/release-please) a partir de los commits:

| Commit que entra a `main` | Efecto en la versión (antes de `1.0.0`) |
|---------------------------|-----------------------------------------|
| `fix(...)` | sube el *patch*: `0.4.1` → `0.4.2` |
| `feat(...)` | sube el *minor*: `0.4.1` → `0.5.0` |
| `feat(...)!` o `BREAKING CHANGE:` | sube el *minor* hasta `1.0.0`; después, el *major* |
| `docs`, `test`, `ci`, `chore`, `build` | no generan versión por sí solos |

- **Qué servicio cambia** se decide por las **rutas** tocadas, no por el ámbito del commit: un
  commit que modifica `services/motor-coincidencias/` suma al release de `motor-coincidencias`.
- Tras cada merge a `main`, release-please mantiene **un único PR de release** con las versiones
  y el `CHANGELOG.md` de cada servicio. Revisa ese PR como cualquier otro.
- Al fusionar el PR de release se crean el tag `<servicio>-vX.Y.Z` (p. ej.
  `motor-coincidencias-v0.5.0`) y su GitHub Release.
- Configuración: `release-please-config.json`, `.release-please-manifest.json` y
  `.github/workflows/release-please.yml`. Para agregar un servicio nuevo, añádelo en ambos JSON.
