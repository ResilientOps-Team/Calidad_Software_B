# SonarCloud (PLT-23)

Análisis estático de cada servicio en [SonarCloud](https://sonarcloud.io/organizations/resilientops-team/projects),
organización `resilientops-team`, con un proyecto por servicio.

| Servicio | Proyecto | Cobertura que se sube |
|----------|----------|-----------------------|
| `motor-coincidencias` | `resilientops-team_motor-coincidencias` | gcovr (`--sonarqube`) |
| `eventos-trazabilidad` | `resilientops-team_eventos-trazabilidad` | pytest-cov (`coverage.xml`) |
| `notificaciones` | `resilientops-team_notificaciones` | pytest-cov (`coverage.xml`) |
| `app-tablero` | `resilientops-team_app-tablero` | `flutter test --coverage` (`lcov.info`) |
| `padron-ciudadano` | `resilientops-team_padron-ciudadano` | JaCoCo; el análisis empieza cuando exista `pom.xml` |

## Cómo funciona

- Cada servicio tiene su `sonar-project.properties` con la clave del proyecto, las carpetas de
  código y pruebas y la ruta del reporte de cobertura. Su grupo puede ajustarlo, por ejemplo
  para agregar exclusiones con `sonar.exclusions`.
- [`sonarcloud.yml`](../../../.github/workflows/sonarcloud.yml) corre en cada PR y en cada push a
  `main`. Solo analiza los servicios que cambiaron; si cambia el propio workflow, los analiza
  todos. Antes del análisis corre las pruebas para generar la cobertura y, en C++, el
  `compile_commands.json`.
- Cada análisis espera el resultado del quality gate (`sonar.qualitygate.wait=true`): si el
  código nuevo no lo cumple, el job `SonarCloud · <servicio>` falla. El job
  `SonarCloud · Resultado` los resume.
- El análisis de `main` es la base contra la que SonarCloud compara el código nuevo de cada PR.

## Quality gate

Todos los proyectos usan el quality gate por defecto de SonarCloud, *Sonar way*, sobre el código
nuevo: sin bugs ni vulnerabilidades nuevas, hotspots de seguridad revisados, cobertura ≥ 80 % y
duplicación ≤ 3 %.

El check `SonarCloud · Resultado` todavía **no es obligatorio** en `main`. Los PR de Dependabot no
reciben el secreto `SONAR_TOKEN`, así que en ellos el análisis se salta. Se volverá obligatorio
cuando los servicios lleven unos días en verde.

## Ver los resultados

- En el PR, en el job `SonarCloud · <servicio>`: el paso *Análisis* enlaza al tablero del
  proyecto.
- En SonarCloud, en la pestaña *Pull Requests* de cada proyecto.

## Rama principal del proyecto

SonarCloud llama `master` a la rama principal de un proyecto creado a mano. Con ese nombre,
`main` queda como rama secundaria y el plan gratuito no deja leer su quality gate: cada push a
`main` falla con *Organization is not allowed to access data from non main branches*.

Al crear un proyecto, en *Administration → Branches and Pull Requests*:

1. Si ya existe una rama `main` secundaria, se borra (menú `⋯` → *Delete branch*).
2. En la rama principal `master`, menú `⋯` → *Rename branch* → `main`.

Para comprobarlo, `isMain` debe ser `true` en la rama `main`:

```bash
curl -s "https://sonarcloud.io/api/project_branches/list?project=resilientops-team_<servicio>"
```

## Secreto y tokens

El workflow usa el secreto `SONAR_TOKEN` del repositorio: un token de usuario de SonarCloud con
permiso para analizar los proyectos de la organización. Un solo token sirve para los cinco
proyectos. Si se cambia, se revoca el anterior en SonarCloud (*My Account → Security*) y se
guarda el nuevo con:

```bash
gh secret set SONAR_TOKEN --repo ResilientOps-Team/Calidad_Software_B
```
