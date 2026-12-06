# language: es
# Responsable: G4 (notificaciones) con G2 (padron-ciudadano)
# Contrato: services/notificaciones/api/openapi.yaml (PRs #131 y #133 de G4)
@cu-06 @requiere-notificaciones @requiere-padron
Característica: CU-06 · Lanzar una campaña y ver su avance
  Como autoridad
  Quiero avisar a los productores de fresa de La Libertad y Arequipa
  Para que cada uno reciba el mensaje en minutos

  Escenario: Una campaña segmentada se completa y reporta su avance
    Dado que soy un usuario con rol "operador"
    Cuando envío el archivo "minagri-muestra.csv" a "/api/v1/importaciones" en el campo "archivo"
    Entonces la respuesta tiene el código 201
    Dado que soy un usuario con rol "autoridad"
    Cuando envío un POST a "/api/v1/campanas" con:
      """
      {
        "nombre": "Alerta de heladas para fresa",
        "plantilla": "Hola {nombres}: se esperan heladas esta semana. Proteja su cultivo.",
        "criterios": {"cultivo": "fresa", "regiones": ["LA LIBERTAD", "AREQUIPA"]}
      }
      """
    Entonces la respuesta tiene el código 201
    Y guardo el campo "id" como "campana"
    Cuando espero hasta 60 segundos a que el campo "estado" de "/api/v1/campanas/{campana}" valga "completada"
    Entonces el campo "fallidos" vale 0
    Y el campo "mensajes_por_segundo" existe
