# language: es
# Responsable: G4 (eventos-trazabilidad) y G5 (app-tablero)
@cu-05 @requiere-eventos
Característica: CU-05 · Ver indicadores por región, provincia y distrito
  Como autoridad
  Quiero ver cuántas atenciones hubo en cada zona
  Para decidir dónde reforzar la atención

  Antecedentes:
    Dado que soy un usuario con rol "autoridad"

  Escenario: Una atención registrada aparece en los indicadores de su región
    Dado que soy un usuario con rol "operador"
    Cuando envío un POST a "/api/v1/eventos" con:
      """
      {
        "tipo": "administracion_medicamento",
        "medicamento": "paracetamol 500 mg",
        "profesional_id": "CMP-054321",
        "especialidad": "medicina general",
        "lat": -15.4997,
        "lon": -70.1333,
        "timestamp": "2026-11-30T15:40:00-05:00"
      }
      """
    Entonces la respuesta tiene el código 201
    Dado que soy un usuario con rol "autoridad"
    Cuando envío un GET a "/api/v1/indicadores?nivel=region&desde=2026-11-01"
    Entonces la respuesta tiene el código 200
    Y el campo "nivel" vale "region"
    Y la lista "indicadores" tiene un elemento con "nombre" igual a "PUNO"

  Esquema del escenario: Los indicadores se agregan por <nivel>
    Cuando envío un GET a "/api/v1/indicadores?nivel=<nivel>"
    Entonces la respuesta tiene el código 200
    Y el campo "nivel" vale "<nivel>"
    Y el campo "indicadores" existe

    Ejemplos:
      | nivel     |
      | region    |
      | provincia |
      | distrito  |
