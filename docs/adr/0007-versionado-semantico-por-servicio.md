# ADR 0007: Versionado semántico independiente por servicio

- Estado: Propuesta
- Fecha: 2026-12-06

## Contexto
Los servicios están en un mismo repositorio, pero cada grupo avanza a su ritmo.

## Decisión
Cada servicio tiene su versión semántica, calculada por release-please a partir de Conventional
Commits, con tags `<servicio>-vX.Y.Z` y versión inicial `0.1.0`.

## Consecuencias
- Cada servicio tiene su CHANGELOG y se publica en un único PR de release.
- El servicio afectado se determina por las rutas modificadas.
- Antes de `1.0.0`, un cambio incompatible sube el *minor*.
- Los mensajes de commit deben cumplir el formato (commitlint).
- `chassis/` no está configurado como paquete con versión propia.