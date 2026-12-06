# Generador de datos sintéticos (DAT-01)

Genera los CSV de 3 "ministerios" (MINSA, MINAGRI y PRODUCE) que el padrón importa y deduplica.
Cada fuente usa un formato distinto y trae errores intencionales: tildes perdidas, apellidos
juntos, typos, DNI faltante, etc. También genera la **verdad**: qué registro pertenece a qué
persona y qué errores tiene, para medir cuántos duplicados detectan el padrón y el motor.

Todos los datos son ficticios (Ley N.º 29733): las combinaciones de nombres son aleatorias y los
correos usan el dominio reservado `ated.test`.

## Uso

Solo usa la biblioteca estándar de Python 3.12+; no hace falta instalar nada.

```bash
cd data/generador
python -m generador --personas 100000 --duplicados 15%
```

| Opción | Por defecto | Significado |
|--------|-------------|-------------|
| `--personas N` | (obligatoria) | Personas distintas |
| `--duplicados P%` | `15%` | Porcentaje de personas con más de un registro. `15` y `15%` significan lo mismo. |
| `--semilla S` | `2026` | La misma semilla genera exactamente los mismos archivos |
| `--salida DIR` | `salida/` | Carpeta de salida (ignorada por git) |

Con 100 000 personas y 15 % de duplicados se generan unos 118 000 registros en ~3 s.

## Salida

```
salida/
├── minsa_pacientes.csv          # fuente 1
├── minagri_productores.csv      # fuente 2
├── produce_administrados.csv    # fuente 3
├── verdad/
│   ├── personas.csv             # la persona "real", sin errores
│   └── registros.csv            # fuente, id_registro, persona_id, errores
└── resumen.json                 # conteos por fuente y por tipo de error
```

**`verdad/` no se importa**: sirve para medir el resultado. Dos registros con el mismo
`persona_id` son la misma persona; los demás pares no lo son. Con eso se calculan la precisión y
el *recall* de la deduplicación (PAD-12, PAD-16, pruebas del motor).

### Duplicados

- `--duplicados 15%` con 100 000 personas → exactamente 15 000 personas tienen 2 o 3 registros
  (80 % tienen una copia extra y 20 % tienen dos).
- La copia extra suele ir a otra fuente, pero el 10 % queda en la **misma** fuente (duplicado
  dentro del mismo ministerio).
- Las filas de cada archivo están barajadas, así que los duplicados no quedan contiguos.
- Hay **homónimos**: personas distintas con el mismo nombre y apellidos, pero con otro DNI y otra
  fecha de nacimiento. No deben fusionarse.

## Las 3 fuentes

| | MINSA | MINAGRI | PRODUCE |
|---|---|---|---|
| Archivo | `minsa_pacientes.csv` | `minagri_productores.csv` | `produce_administrados.csv` |
| Separador | `,` | `;` | `\|` |
| Codificación | UTF-8 | UTF-8 **con BOM** | **ISO-8859-1** (latin-1) |
| Fin de línea | LF | **CRLF** | LF |
| Apellidos | `apellido_paterno`, `apellido_materno` | **una sola columna** `APELLIDOS` | `ape_paterno`, `ape_materno` |
| Mayúsculas | Como se escriben (`José Luis`) | MAYÚSCULAS | MAYÚSCULAS |
| Fecha de nacimiento | `1985-03-14` | `14/03/1985` | `19850314` |
| Sexo | `M` / `F` | — | `MASCULINO` / `FEMENINO` |
| Ubigeo | Código `010101` | Nombres: departamento, provincia, distrito | Número: `10101` (perdió el 0 inicial) |
| Extra | — | `CULTIVO`, `HECTAREAS` (`2,50`), `CELULAR`, `CORREO` | `actividad` |
| Peso como fuente principal | 45 % | 35 % | 20 % |

Cabeceras exactas:

```text
MINSA    id_registro,dni,nombres,apellido_paterno,apellido_materno,fecha_nacimiento,sexo,ubigeo_domicilio
MINAGRI  CODIGO;NRO_DOCUMENTO;APELLIDOS;NOMBRES;FEC_NACIMIENTO;DEPARTAMENTO;PROVINCIA;DISTRITO;CULTIVO;HECTAREAS;CELULAR;CORREO
PRODUCE  cod_administrado|tipo_documento|num_documento|ape_paterno|ape_materno|nombres|fec_nac|sexo|cod_ubigeo|actividad
```

Los ids tienen la forma `MINSA-0000123`, `MINAGRI-0004571` y `PRODUCE-0000077`, compatibles con
`IdRegistro` del contrato del motor. Todas las personas de MINAGRI son productores, con cultivo,
hectáreas, celular y correo; la fresa es el cultivo más frecuente (caso de notificaciones).

## Errores intencionales

Cada error se sortea por registro, de forma independiente y con su probabilidad. En
`verdad/registros.csv` se anota solo si cambió algo: quitarle las tildes a "Ana" no cuenta.

| Error (`errores`) | Probabilidad | Qué hace | Ejemplo | Fuentes |
|-------------------|:-----:|----------|---------|---------|
| `sin_tildes` | 25 % | Quita tildes y diéresis; la Ñ pasa a N | `Núñez` → `Nunez` | todas |
| `typo` | 8 % | Un error de tipeo o fonético en un nombre o apellido: s↔z, v↔b, ll↔y, hu↔gu, letra omitida, repetida o transpuesta | `Flores` → `Florez`, `Huamán` → `Guamán` | todas |
| `apellidos_juntos` | 6 % | Los dos apellidos en el paterno y el materno vacío | paterno `Núñez Quispe`, materno vacío | MINSA, PRODUCE |
| `sin_apellido_materno` | 4 % | Falta el apellido materno | | todas |
| `segundo_nombre_omitido` | 10 % | Solo el primer nombre | `José Luis` → `José` | todas |
| `espacios_extra` | 5 % | Espacios al inicio, al final o dobles | `" Quispe  "` | todas |
| `dni_faltante` | 7 % | DNI vacío | | todas |
| `dni_sin_cero` | 60 % de los DNI que empiezan en 0 | El DNI pierde los ceros iniciales (se guardó como número) | `01340220` → `1340220` | MINAGRI |
| `fecha_faltante` | 3 % | Fecha de nacimiento vacía | | todas |

## Muestra versionada

[`muestra/`](muestra/) tiene la salida de
`python -m generador --personas 200 --duplicados 15% --salida muestra` (237 registros, con todos
los tipos de error), para escribir parsers y pruebas sin correr el generador. Su
`.gitattributes` evita que git cambie los finales de línea, el BOM o la codificación.
`tests/test_muestra.py` falla si la muestra deja de coincidir con el código; en ese caso,
regenérala con esa misma orden.

## Limitaciones

- Los ubigeos son la misma semilla de 28 distritos de `eventos-trazabilidad` (las capitales
  departamentales y algunos distritos). Se reemplazan por el catálogo del INEI cuando llegue
  DAT-02 (`generador/catalogos.py`).
- El ubigeo de la parcela de MINAGRI es el mismo que el del domicilio.

## Desarrollo

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest              # pruebas unitarias y de punta a punta; cobertura >= 70 %
ruff check .
mypy                # --strict en todo el paquete
```

| Módulo | Contenido |
|--------|-----------|
| `generador/catalogos.py` | Nombres, apellidos, ubigeos, cultivos y actividades |
| `generador/personas.py` | Persona canónica: DNI único, edad entre 18 y 90 años, datos de productor |
| `generador/errores.py` | Los 9 tipos de error y sus probabilidades |
| `generador/fuentes.py` | Formato de cada ministerio |
| `generador/generacion.py` | Reparto de duplicados entre fuentes y escritura de archivos |
| `generador/cli.py` | Línea de comandos |
