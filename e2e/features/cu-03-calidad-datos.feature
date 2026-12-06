# language: es
# Responsable: G2 (padron-ciudadano) con G3 (motor-coincidencias)
# Borrador de G1 según la sección 2.2 de la arquitectura: G2 ajusta campos y códigos a su contrato.
@cu-03 @requiere-padron @requiere-motor
Característica: CU-03 · Ver el reporte de calidad de datos
  Como funcionario
  Quiero ver cuántos duplicados e inconsistencias se detectaron
  Para medir la calidad de las fuentes

  Escenario: El reporte de calidad muestra los duplicados detectados
    Dado que soy un usuario con rol "operador"
    Cuando envío el archivo "minagri-muestra.csv" a "/api/v1/importaciones" en el campo "archivo"
    Entonces la respuesta tiene el código 201
    Dado que soy un usuario con rol "funcionario"
    Cuando envío un GET a "/api/v1/calidad-datos"
    Entonces la respuesta tiene el código 200
    Y el campo "duplicados" existe
