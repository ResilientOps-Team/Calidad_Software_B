# language: es
# Responsable: G2 (padron-ciudadano) y G5 (app-tablero)
# Borrador de G1 según la sección 2.2 de la arquitectura: G2 ajusta campos y códigos a su contrato.
@cu-02 @requiere-padron @requiere-motor
Característica: CU-02 · Consultar a un ciudadano y ver de qué fuentes proviene
  Como funcionario
  Quiero buscar a una persona por DNI
  Para ver su ID único y el linaje de cada dato

  Escenario: Un ciudadano importado se encuentra por DNI con sus fuentes
    Dado que soy un usuario con rol "operador"
    Cuando envío el archivo "minagri-muestra.csv" a "/api/v1/importaciones" en el campo "archivo"
    Entonces la respuesta tiene el código 201
    Dado que soy un usuario con rol "funcionario"
    Cuando envío un GET a "/api/v1/ciudadanos?dni=00000001"
    Entonces la respuesta tiene el código 200
    Y el campo "fuentes" tiene al menos 1 elementos

  Escenario: Un DNI que no existe responde 404 en formato RFC 9457
    Dado que soy un usuario con rol "funcionario"
    Cuando envío un GET a "/api/v1/ciudadanos/00000000-0000-0000-0000-000000000000"
    Entonces la respuesta tiene el código 404
    Y la respuesta es un problema RFC 9457
    Y la respuesta conserva el trace_id que envié
