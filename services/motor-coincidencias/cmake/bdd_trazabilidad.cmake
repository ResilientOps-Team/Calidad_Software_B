# Prueba bdd_trazabilidad (MOT-10): cada escenario de features/*.feature tiene
# su prueba en tests/bdd (un comentario "// Escenario: <titulo>" sobre el
# TEST_F) y cada prueba nombra un escenario que existe. Asi el .feature no se
# separa de lo que de verdad se prueba.
#
# Uso: cmake -DFEATURES=<carpeta> -DPRUEBAS=<carpeta> -P bdd_trazabilidad.cmake

# En modo -P no hay politicas fijadas: IN_LIST necesita CMP0057 (3.3).
cmake_minimum_required(VERSION 3.22)

file(GLOB _features "${FEATURES}/*.feature")
file(GLOB _pruebas "${PRUEBAS}/*.cpp")

# Titulos de una lista de archivos: las lineas que empiezan con `prefijo`, sin
# el prefijo ni los espacios de los extremos.
function(titulos salida regex_prefijo)
  set(_titulos "")
  foreach(_archivo IN LISTS ARGN)
    file(STRINGS "${_archivo}" _lineas ENCODING UTF-8 REGEX "${regex_prefijo}")
    foreach(_linea IN LISTS _lineas)
      string(REGEX REPLACE "${regex_prefijo}" "" _titulo "${_linea}")
      string(STRIP "${_titulo}" _titulo)
      list(APPEND _titulos "${_titulo}")
    endforeach()
  endforeach()
  set(${salida} "${_titulos}" PARENT_SCOPE)
endfunction()

titulos(_escenarios "^[ \t]*(Escenario|Esquema del escenario):" ${_features})
titulos(_probados "^[ \t]*// Escenario:" ${_pruebas})

set(_errores "")
if(NOT _escenarios)
  list(APPEND _errores "no hay escenarios en ${FEATURES}")
endif()
foreach(_titulo IN LISTS _escenarios)
  if(NOT _titulo IN_LIST _probados)
    list(APPEND _errores "escenario sin prueba: ${_titulo}")
  endif()
endforeach()
foreach(_titulo IN LISTS _probados)
  if(NOT _titulo IN_LIST _escenarios)
    list(APPEND _errores "prueba de un escenario que no existe: ${_titulo}")
  endif()
endforeach()
function(repetidos salida donde)
  set(_unicos ${ARGN})
  list(REMOVE_DUPLICATES _unicos)
  list(LENGTH ARGN _total)
  list(LENGTH _unicos _distintos)
  if(NOT _total EQUAL _distintos)
    set(${salida} "titulos de escenario repetidos en ${donde}" PARENT_SCOPE)
  endif()
endfunction()
repetidos(_rep_features "el .feature" ${_escenarios})
repetidos(_rep_pruebas "las pruebas" ${_probados})
list(APPEND _errores ${_rep_features} ${_rep_pruebas})

if(_errores)
  list(JOIN _errores "\n  " _texto)
  message(FATAL_ERROR "Trazabilidad BDD:\n  ${_texto}")
endif()
list(LENGTH _escenarios _n)
message(STATUS "Trazabilidad BDD: ${_n} escenarios, cada uno con su prueba")
