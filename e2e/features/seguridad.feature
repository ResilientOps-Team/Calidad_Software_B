# language: es
# Responsable: G1 · Estándar: chassis/cross-cutting/security/ESTANDAR.md (PLT-15)
@seguridad @requiere-autenticacion
Característica: Las APIs no públicas exigen token
  Como plataforma
  Quiero que el gateway rechace las peticiones sin token
  Para que nadie consulte datos del padrón sin autenticarse

  Esquema del escenario: Sin token, <ruta> responde 401
    Dado que no envío token
    Cuando envío un GET a "<ruta>"
    Entonces la respuesta tiene el código 401
    Y la respuesta es un problema RFC 9457
    Y la respuesta conserva el trace_id que envié

    Ejemplos:
      | ruta                              |
      | /api/v1/eventos/cualquiera        |
      | /api/v1/indicadores               |
      | /api/v1/ciudadanos?dni=00000001   |
      | /api/v1/campanas/cualquiera       |
