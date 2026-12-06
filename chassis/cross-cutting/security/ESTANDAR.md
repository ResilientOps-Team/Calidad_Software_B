# Estándar de seguridad

## Autenticación

Toda API no pública exige la cabecera `Authorization: Bearer <JWT>`. El gateway valida el
JWT: sin token, una API no pública responde 401 (PLT-15).

`/health`, `/ready` y `/metrics` no exigen token. `motor-coincidencias` es un servicio interno:
no se publica por el gateway y no exige token (`services/motor-coincidencias/api/openapi.yaml`).

## Roles

Los roles del sistema son `operador`, `funcionario` y `autoridad`.

## Secretos

No hay secretos en el código. Tampoco se suben a Git archivos `.env`, tokens, contraseñas ni
datos personales reales (`CONTRIBUTING.md`).

## Implementación

- El gateway (Traefik) valida el JWT con un `forwardAuth` hacia `emisor-tokens`, que también
  emite tokens de desarrollo en `POST /auth/token` (`deploy/gateway/`, PLT-15).
- Las librerías del chasis de Java (PAD-05) y de Python (EVT-05) incluyen la validación de JWT.

## Requisitos relacionados

| Requisito | Meta |
|-----------|------|
| RNF-SEG-01 | Las APIs no públicas exigen token en el 100 % de sus endpoints |
| RNF-SEG-02 | 0 hallazgos de secretos en el código |