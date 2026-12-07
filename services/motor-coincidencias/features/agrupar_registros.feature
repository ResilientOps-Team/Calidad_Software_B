# language: es
# MOT-10: escenarios del motor como componente. No los ejecuta Behave: cada
# escenario es un TEST_F de GoogleTest en tests/bdd/test_agrupar_registros.cpp,
# con su titulo en un comentario "// Escenario:". La prueba bdd_trazabilidad de
# CTest comprueba que los dos lados coincidan. Los escenarios de punta a punta
# con el padron estan en e2e/features (CU-01 a CU-03).
Característica: Reconocer a la misma persona en registros de distintos ministerios
  Como padrón ciudadano
  Quiero saber qué registros de distintas fuentes son la misma persona
  Para consolidarlos bajo un solo ID

  Antecedentes:
    Dado un umbral de coincidencia de 0.92

  Escenario: La misma persona escrita con y sin tildes en dos ministerios queda en un grupo
    Dado los registros
      | id             | nombres | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-000123   | José    | Quispe           | Mamani           | 1985-03-14       |
      | PRODUCE-000077 | JOSE    | QUISPE           | MAMANÍ           | 1985-03-14       |
    Cuando agrupo los registros
    Entonces "MINSA-000123" y "PRODUCE-000077" forman un grupo
    Y el par tiene score 1

  Escenario: Una errata en el apellido materno se tolera
    Dado los registros
      | id         | nombres     | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-0001 | María Elena | Huamán           | Ccori            | 1990-07-02       |
      | SIS-0001   | MARIA ELENA | HUAMAN           | CCORY            | 1990-07-02       |
    Cuando agrupo los registros
    Entonces "MINSA-0001" y "SIS-0001" forman un grupo
    Y el par tiene score 0.9733

  Escenario: Dos personas distintas con la misma inicial y el mismo año no se agrupan
    Dado los registros
      | id         | nombres | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-0002 | Rosa    | Flores           | Ccahuana         | 1990-07-02       |
      | SIS-0002   | Carlos  | Fernández        | Ticona           | 1990-07-02       |
    Cuando comparo los dos registros
    Entonces el score total es 0.4861
    Cuando agrupo los registros
    Entonces no se forma ningún grupo

  Escenario: Sin apellido materno se compara con los demás campos
    Dado los registros
      | id         | nombres | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-0003 | Rosa    | Flores           | Ccahuana         | 1990-07-02       |
      | MIDIS-0003 | ROSA    | FLORES           |                  | 1990-07-02       |
    Cuando comparo los dos registros
    Entonces el apellido materno no se compara
    Cuando agrupo los registros
    Entonces "MINSA-0003" y "MIDIS-0003" forman un grupo

  Escenario: Los grupos son transitivos aunque los extremos no lleguen al umbral
    Dado los registros
      | id         | nombres     | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-0004 | Juan Carlos | Quispe           | Mamani           | 1985-03-14       |
      | SIS-0004   | Juan Carlos | Quispe           | Mam              | 1985-03-14       |
      | MIDIS-0004 | Juan        | Quispe           | Mam              | 1985-03-14       |
    Cuando agrupo los registros
    Entonces "MINSA-0004", "SIS-0004" y "MIDIS-0004" forman un grupo
    Y los pares sobre el umbral son "MINSA-0004" con "SIS-0004" y "MIDIS-0004" con "SIS-0004"

  Escenario: Un registro sin fecha de nacimiento se compara con los de su inicial
    Dado los registros
      | id         | nombres | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-0005 | Rosa    | Flores           | Ccahuana         | 1990-07-02       |
      | SIS-0005   | ROSA    | FLORES           | CCAHUANA         |                  |
    Cuando agrupo los registros
    Entonces "MINSA-0005" y "SIS-0005" forman un grupo

  # Limites conocidos del blocking (inicial del paterno + año): el motor solo
  # compara registros del mismo bloque. Ver "Algoritmo de similitud" en el README.

  Escenario: Límite conocido, con distinto año de nacimiento no se comparan
    Dado los registros
      | id         | nombres | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-0006 | Rosa    | Flores           | Ccahuana         | 1990-07-02       |
      | SIS-0006   | ROSA    | FLORES           | CCAHUANA         | 1991-07-02       |
    Cuando agrupo los registros
    Entonces no se forma ningún grupo

  Escenario: Límite conocido, una errata en la inicial del apellido paterno no se detecta
    Dado los registros
      | id         | nombres | apellido_paterno | apellido_materno | fecha_nacimiento |
      | MINSA-0007 | José    | Quispe           | Mamani           | 1985-03-14       |
      | SIS-0007   | José    | Wuispe           | Mamani           | 1985-03-14       |
    Cuando comparo los dos registros
    Entonces el score total es 0.963
    Cuando agrupo los registros
    Entonces no se forma ningún grupo
