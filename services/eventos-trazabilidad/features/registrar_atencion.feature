# language: es
Característica: Registrar una atención y verla en los indicadores de su región
  Como responsable de salud de una región
  Quiero que cada atención registrada se ubique y enriquezca automáticamente
  Para ver los indicadores de mi región sin digitar datos de más

  Antecedentes:
    Dado que el servicio de eventos con trazabilidad está disponible

  Escenario: Una atención registrada en Puno aparece en los indicadores de la región
    Cuando registro una atención con "aspirina 100 mg" en las coordenadas -15.8402, -70.0219 el "2026-11-30T09:15:00-05:00"
    Entonces el evento queda ubicado en el distrito "PUNO" de la región "PUNO"
    Y el evento trae al menos 20 datos derivados
    Y los indicadores por "region" muestran 1 evento para "PUNO"

  Escenario: Atenciones de distintas provincias de Puno suman en la misma región
    Cuando registro una atención con "aspirina 100 mg" en las coordenadas -15.8402, -70.0219 el "2026-11-30T09:15:00-05:00"
    Y registro una atención con "paracetamol 500 mg" en las coordenadas -15.4997, -70.1333 el "2026-11-30T15:40:00-05:00"
    Y registro una atención con "aspirina 100 mg" en las coordenadas -12.0464, -77.0428 el "2026-11-30T10:00:00-05:00"
    Entonces los indicadores por "region" muestran 2 eventos para "PUNO"
    Y los indicadores por "region" muestran 1 evento para "LIMA"
    Y los indicadores por "provincia" muestran 1 evento para "SAN ROMAN"

  Escenario: Las atenciones anteriores a la fecha consultada no se cuentan
    Cuando registro una atención con "aspirina 100 mg" en las coordenadas -15.8402, -70.0219 el "2026-10-15T09:15:00-05:00"
    Y registro una atención con "aspirina 100 mg" en las coordenadas -15.8402, -70.0219 el "2026-11-30T09:15:00-05:00"
    Entonces desde "2026-11-01" los indicadores por "region" muestran 1 evento para "PUNO"

  Esquema del escenario: El turno de la atención se deriva de la hora local en Perú
    Cuando registro una atención con "aspirina 100 mg" en las coordenadas -15.8402, -70.0219 el "<momento>"
    Entonces el evento queda en el turno "<turno>"

    Ejemplos:
      | momento                   | turno  |
      | 2026-11-30T09:15:00-05:00 | manana |
      | 2026-11-30T15:00:00-05:00 | tarde  |
      | 2026-11-30T23:30:00-05:00 | noche  |
      | 2026-12-01T02:00:00Z      | noche  |
