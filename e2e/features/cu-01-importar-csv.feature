# language: es
# Responsable: G2 (padron-ciudadano) con G3 (motor-coincidencias)
# Borrador de G1 según la sección 2.2 de la arquitectura: G2 ajusta campos y códigos a su contrato.
@cu-01 @requiere-padron @requiere-motor
Característica: CU-01 · Importar un CSV de un ministerio
  Como operador de datos
  Quiero importar el padrón de productores del MINAGRI
  Para consolidarlo en el padrón único

  Escenario: Se importa un CSV y se consolidan las personas repetidas
    Dado que soy un usuario con rol "operador"
    Cuando envío el archivo "minagri-muestra.csv" a "/api/v1/importaciones" en el campo "archivo"
    Entonces la respuesta tiene el código 201
    Y el campo "id" existe
    Y la respuesta conserva el trace_id que envié
