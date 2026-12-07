# language: es
# PAD-16: mismo ciudadano escrito distinto en dos fuentes → una sola identidad con linaje.
Característica: Importar dos fuentes con el mismo ciudadano escrito distinto
  Para consolidar el padrón único
  Como operador de datos
  Quiero que dos fuentes con la misma persona escrita distinto queden en un solo ciudadano

  Escenario: MINSA y PRODUCE traen el mismo DNI con nombres distintos
    Dado un registro de MINSA con DNI "42388604" y nombres "José Luis" apellido "Núñez"
    Y un registro de PRODUCE con DNI "42388604" y nombres "JOSE" apellido "NUNES"
    Cuando se consolidan las fuentes
    Entonces queda 1 ciudadano
    Y el ciudadano conserva el linaje de las fuentes MINSA y PRODUCE

  Escenario: Sin DNI se fusiona por similitud del motor y misma fecha de nacimiento
    Dado un registro de MINSA con DNI "42388604" y nombres "José" apellido "Núñez"
    Y un registro de MINAGRI sin DNI con nombres "JOSE" apellido "NUNEZ" nacido el "1985-03-14"
    Y el motor reporta similitud 0.96 entre esos registros
    Cuando se consolidan las fuentes
    Entonces queda 1 ciudadano
    Y el ciudadano conserva el linaje de las fuentes MINSA y MINAGRI
