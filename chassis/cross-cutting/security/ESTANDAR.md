# Estándar de seguridad

## Autenticación

Toda API no pública exige la cabecera `Authorization: Bearer <JWT>`. El gateway valida el
JWT y responde 401 cuando falta el token en una API no pública (PLT-15).

## Roles

Los roles del sistema son `operador`, `funcionario` y `autoridad`.

## Secretos

No hay secretos en el código. Tampoco se suben a Git archivos `.env`, tokens, contraseñas ni
datos personales reales (`CONTRIBUTING.md`).

## Implementación

- El gateway (Traefik) valida el JWT y tiene un emisor de tokens de desarrollo (PLT-15).
- Las librerías del chasis de Java (PAD-05) y de Python (EVT-05) incluyen la validación de JWT.

## Requisitos relacionados

| Requisito | Meta |
|-----------|------|
| RNF-SEG-01 | Las APIs no públicas exigen token en el 100 % de sus endpoints |
| RNF-SEG-02 | 0 hallazgos de secretos en el código |