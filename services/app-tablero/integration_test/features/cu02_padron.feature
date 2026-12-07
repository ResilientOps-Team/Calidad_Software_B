# language: es
#
# CU-02 · Consulta del padrón desde el tablero (APP-11).
#
# integration_test/cu02_padron_test.dart ejecuta cada escenario en Chrome
# headless con integration_test: un escenario('...') por escenario de este
# archivo, con el mismo título y los pasos como comentarios. La prueba
# test/bdd/escenarios_test.dart comprueba que los títulos coincidan.
#
# La app corre completa (pantallas, estado, repositorios HTTP y cliente del
# chasis) contra un gateway simulado con las respuestas de los contratos.

Característica: Consultar a una persona del padrón por su DNI
  Como funcionario del gobierno regional
  Quiero buscar a una persona por su DNI en el tablero
  Para ver sus datos consolidados y de qué fuentes vienen

  Antecedentes:
    Dado que inicié sesión como "ana" con el rol "Funcionario"
    Y abrí el módulo "Padrón"

  Escenario: La persona está en el padrón
    Cuando busco el DNI "00000001"
    Entonces veo el indicador de carga en el primer cuadro
    Y en 1 segundo o menos veo a "ROSA ELENA QUISPE MAMANI"
    Y veo que sus datos vienen de "MINAGRI, MINSA"
    Y el linaje muestra "MINAGRI · MINAGRI-0000001" y "MINSA · MINSA-0000042"
    Y la búsqueda llevó el JWT de la sesión y la cabecera traceparent

  Escenario: Nadie tiene ese DNI
    Cuando busco el DNI "99999999"
    Entonces veo "No hay nadie con el DNI 99999999 en el padrón."

  Escenario: El DNI no tiene 8 dígitos
    Cuando busco el DNI "1234"
    Entonces veo "El DNI tiene 8 dígitos."
    Y el tablero no llama al padrón

  Escenario: El padrón no responde y el resto del tablero sigue operativo
    Dado que el padrón responde 503
    Cuando busco el DNI "00000001"
    Entonces el tablero reintenta la búsqueda 3 veces
    Y veo el error "Servicio no disponible" con la traza de la petición
    Cuando vuelvo al inicio
    Entonces la sesión de "ana" sigue abierta
    Cuando el padrón se recupera y busco otra vez el DNI "00000001"
    Entonces veo a "ROSA ELENA QUISPE MAMANI"

  Escenario: La sesión vence durante la búsqueda
    Dado que el gateway responde 401 porque el token venció
    Cuando busco el DNI "00000001"
    Entonces vuelvo al inicio de sesión con el aviso "Sesión vencida"
