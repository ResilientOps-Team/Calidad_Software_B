# language: es
# Responsable: G4 (eventos-trazabilidad) · Contrato: services/eventos-trazabilidad/api/openapi.yaml
@cu-04 @requiere-eventos
Característica: CU-04 · Registrar una atención médica y ver sus datos derivados
  Como establecimiento de salud
  Quiero registrar una atención con lo mínimo
  Para que el sistema derive el resto de datos y los sume a los indicadores

  Antecedentes:
    Dado que soy un usuario con rol "operador"

  Escenario: Una atención de aspirina en Puno se enriquece y se puede consultar
    Cuando envío un POST a "/api/v1/eventos" con:
      """
      {
        "tipo": "administracion_medicamento",
        "medicamento": "aspirina 100 mg",
        "profesional_id": "CMP-012345",
        "especialidad": "medicina general",
        "lat": -15.8402,
        "lon": -70.0219,
        "timestamp": "2026-11-30T09:15:00-05:00"
      }
      """
    Entonces la respuesta tiene el código 201
    Y el campo "derivados.region" vale "PUNO"
    Y el campo "derivados.distrito" vale "PUNO"
    Y el campo "derivados.turno" vale "manana"
    Y guardo el campo "id" como "evento"
    Cuando envío un GET a "/api/v1/eventos/{evento}"
    Entonces la respuesta tiene el código 200
    Y el campo "id" vale "{evento}"
    Y el campo "entrada.medicamento" vale "aspirina 100 mg"

  Escenario: Un evento que no existe responde 404 en formato RFC 9457
    Cuando envío un GET a "/api/v1/eventos/3f1c2a9e-8b7d-4e21-9c55-0a6b2d4e7f10"
    Entonces la respuesta tiene el código 404
    Y la respuesta es un problema RFC 9457
    Y la respuesta conserva el trace_id que envié
