# ADR 0002: Un stack por servicio, según el temario

- Estado: Propuesta
- Fecha: 2026-12-06

## Contexto
El curso exige cubrir sus 8 módulos en Python, C++, Flutter/Dart y Java/Spring Boot.

## Decisión
| Componente | Stack | Grupo |
|------------|-------|-------|
| `padron-ciudadano` | Java 21, Spring Boot 3, Maven | G2 |
| `motor-coincidencias` | C++20, CMake, CTest | G3 |
| `eventos-trazabilidad` | Python 3.12, FastAPI, pytest | G4 |
| `notificaciones` y worker | Python 3.12, FastAPI, pytest | G4 |
| `app-tablero` | Flutter 3 (web), Dart | G5 |

## Consecuencias
- Cada stack necesita su propia librería del chasis y su workflow de CI.
- Los estándares deben ser independientes del lenguaje.
- Los componentes se comunican por API o mensajes, no compartiendo código de negocio.