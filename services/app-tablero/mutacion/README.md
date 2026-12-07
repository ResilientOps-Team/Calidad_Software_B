# Mutation testing del dominio (APP-16)

Evidencia de RNF-APP-22
([requisitos de G5](../../../docs/criterios-calidad-costos/requisitos-servicios/g5-app-tablero.md)):
**mutation score ≥ 60 %** en `lib/src/domain`.

## Qué hace

[`mutation_test`](https://pub.dev/packages/mutation_test) 1.8.1 cambia el código del dominio de a
un cambio por vez (un *mutante*): invierte una comparación, cambia un `+` por un `-`, borra una
llamada, etc. Con cada mutante ejecuta `flutter test test/src/domain`:

- si alguna prueba falla, o el código mutado no compila, el mutante queda **detectado**;
- si todas pasan, el mutante **sobrevive**: hay un cambio de comportamiento que las pruebas no
  notan.

El *mutation score* es el porcentaje de mutantes detectados. Si queda por debajo del 60 %,
`mutation_test` termina con error.

La configuración está en [`dominio.xml`](dominio.xml): los archivos, el comando de pruebas, el
umbral y unas reglas propias de Dart que las incorporadas no tienen (`<` y `>`, `isBefore`,
`startsWith` y el orden de un `compareTo`).

## Ejecutar en local

Desde `services/app-tablero` (en Windows, en Git Bash):

```bash
flutter pub get
dart pub global activate mutation_test 1.8.1
dart pub global run mutation_test mutacion/dominio.xml
```

Tarda varios minutos: ejecuta las pruebas del dominio una vez por mutante. El reporte queda en
`mutation-test-report/mutation-test-report.html` (no se versiona). Ábrelo en el navegador: las
líneas en rojo tienen mutantes que sobrevivieron y, al hacer clic, se ve el cambio exacto.

`mutation_test` modifica los archivos de `lib/src/domain` mientras corre y los restaura al
terminar. Si lo interrumpes a la mitad, revisa con `git status` y, si quedó un archivo cambiado,
restáuralo con `git restore lib/src/domain`.

## En la CI

[`mutacion-tablero.yml`](../../../.github/workflows/mutacion-tablero.yml) lo ejecuta en los PR
que cambian el dominio, sus pruebas, esta carpeta o el propio workflow, y también a mano desde
*Actions*. Como el de G4 (`mutacion-g4.yml`), no es un check obligatorio porque tarda más que el
resto. El resumen del job muestra el resultado y el reporte HTML queda en el artefacto
`mutacion-app-tablero` (14 días).

## Cómo mejorar el score

1. Abre el reporte y busca las líneas en rojo.
2. Para cada mutante que sobrevivió, escribe una prueba que falle con el cambio y pase con el
   código original.
3. Algunos mutantes son **equivalentes**: el cambio no altera el comportamiento (por ejemplo,
   `x < 0 ? 0 : x` frente a `x <= 0 ? 0 : x`). Esos no se pueden detectar y está bien que
   sobrevivan; por eso el umbral no es 100 %.
