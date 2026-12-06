# Catálogo de ubigeos del INEI (DAT-02)

Contiene los códigos de ubicación geográfica (ubigeo) del Perú, publicados por el INEI:
**25 departamentos, 196 provincias y 1874 distritos**. Es la referencia oficial para validar
ubigeos y obtener nombres de departamento, provincia y distrito en todo el proyecto.

## Archivos

| Archivo | Para qué |
|---------|----------|
| [`ubigeo_distritos.csv`](ubigeo_distritos.csv) | **Catálogo para usar**: UTF-8, separado por comas, finales LF, un distrito por fila |
| [`fuente/UBIGEODISTRITOS.csv`](fuente/UBIGEODISTRITOS.csv) | Datos de la fuente tal como se descargaron, sin tocar |
| [`fuente/DiccionariodeDatosSEGDI.pdf`](fuente/DiccionariodeDatosSEGDI.pdf) | Diccionario de datos oficial del INEI |
| [`convertir.py`](convertir.py) | Genera `ubigeo_distritos.csv` desde la fuente y valida ambos |
| [`tests/`](tests/) | Pruebas del conversor y del catálogo |

### `ubigeo_distritos.csv`

| Columna | Origen en la fuente | Descripción |
|---------|---------------------|-------------|
| `ubigeo` | `IDDIST` | Código de 6 dígitos `DDPPdd`, con los ceros iniciales (`010101`) |
| `departamento` | `NOMBDEP` | Nombre del departamento |
| `provincia` | `NOMBPROV` | Nombre de la provincia |
| `distrito` | `NOMBDIST` | Nombre del distrito |
| `capital_legal` | `NOM_CAPITAL (LEGAL)` | Nombre oficial de la capital del distrito, sin la marca de nota |
| `nota_capital` | `NOM_CAPITAL (LEGAL)` | Número de nota al pie que traía la capital (`PUEBLO LIBRE /1` → `1`); vacío si no tiene |

Los códigos de departamento y de provincia son los prefijos del ubigeo: `ubigeo[:2]` y
`ubigeo[:4]`. Por ejemplo, `211101` es Puno (`21`), San Román (`2111`) y Juliaca.

```python
import csv
with open("data/ubigeo/ubigeo_distritos.csv", encoding="utf-8", newline="") as f:
    distritos = {fila["ubigeo"]: fila for fila in csv.DictReader(f)}
```

## Fuente

| | |
|---|---|
| Conjunto de datos | **Código de ubicación geográfica en el Perú** |
| Publica | Instituto Nacional de Estadística e Informática (INEI) |
| Portal | [Plataforma Nacional de Datos Abiertos](https://www.datosabiertos.gob.pe/dataset/c%C3%B3digo-de-ubicaci%C3%B3n-geogr%C3%A1fica-en-el-per%C3%BA-instituto-nacional-de-estad%C3%ADstica-e-inform%C3%A1tica) |
| Identificador | `f6e181e2-192d-44ca-8784-fc5364e498c2` |
| Recursos | `UBIGEODISTRITOS.XLSX` y `DiccionariodeDatosSEGDI.DOCX` |
| Fecha de lanzamiento / modificación en el portal | 2018-05-02 / 2025-12-17 |
| Versión del diccionario de datos | `INEI_v0.1_20180301` |
| Norma | Resolución Jefatural N.º 149-2001-INEI (norma técnica del código de ubicación geográfica) |
| Descargado | 2026-12-05, a mano desde el navegador: el portal rechaza las descargas automatizadas (HTTP 418) |

**Conversión de formato.** El portal publica un XLSX y un DOCX. Al descargarlos se guardaron como
CSV y PDF, que es lo que está en `fuente/`. El CSV quedó como lo exporta Excel en Windows:
codificación cp1252, separador `;` y finales CRLF. El `.gitattributes` evita que git modifique
esos bytes. El XLSX original no se conserva.

| Archivo de `fuente/` | SHA-256 |
|----------------------|---------|
| `UBIGEODISTRITOS.csv` | `b736a94d2aed41d380e4819ae7e6e97321b839fcb4609b26c122d57b31407273` |
| `DiccionariodeDatosSEGDI.pdf` | `0c158809a89e4129d263390cbabb0f4a997cadc9939bf22f94f7bb4d117ae361` |

## Licencia y atribución

El INEI publica este conjunto de datos bajo la **Open Data Commons Attribution License
(ODC-BY) 1.0**: <https://opendatacommons.org/licenses/by/1-0/>. El portal la enlaza en
<http://opendefinition.org/licenses/odc-by/>.

La licencia permite copiar, redistribuir y adaptar los datos, siempre que se **atribuya la
fuente** y se mantenga el aviso de la licencia. Por eso, al reutilizar `ubigeo_distritos.csv`
(en un servicio, un tablero o un reporte), incluye este aviso:

> Contiene datos del "Código de ubicación geográfica en el Perú", del Instituto Nacional de
> Estadística e Informática (INEI), publicados en la Plataforma Nacional de Datos Abiertos
> bajo la licencia Open Data Commons Attribution License 1.0.

ODC-BY cubre los datos. `convertir.py` y las pruebas son código del proyecto.

## Cómo se transforma la fuente

`convertir.py` usa solo la biblioteca estándar y hace lo siguiente:

1. Lee `fuente/UBIGEODISTRITOS.csv` (cp1252, `;`) y comprueba que la cabecera sea la del
   diccionario de datos.
2. **No cambia ningún nombre**: no agrega tildes, no corrige, no cambia mayúsculas.
3. Separa la marca de nota de la capital (`PUEBLO LIBRE /1` → `PUEBLO LIBRE` y `1`).
4. Valida el catálogo:
   - códigos de 6 dígitos, únicos y ordenados;
   - ningún nombre vacío ni con espacios de más;
   - cada código de departamento y de provincia tiene un solo nombre;
   - totales de 25, 196 y 1874.
5. Escribe `ubigeo_distritos.csv` en UTF-8, separado por comas y con finales LF.

```bash
cd data/ubigeo
python convertir.py              # regenera ubigeo_distritos.csv
python convertir.py --verificar  # falla si la fuente es inválida o el CSV no está al día
pytest                           # pruebas (requiere pytest)
```

## Particularidades de los datos oficiales

- **Mayúsculas y sin tildes**, salvo la Ñ (103 distritos, como `NEPEÑA`). Quien compare con
  nombres escritos a mano debe normalizar primero, igual que hace el motor de coincidencias.
- Algunos nombres oficiales son poco comunes y se conservan tal cual, por ejemplo
  `ANCO_HUALLO` (030602), con guion bajo.
- **Notas al pie sin texto.** 17 capitales traen una marca `/1` … `/18`; no existe la `/17`. Las
  notas no vienen en la fuente, así que el número se conserva en `nota_capital`, pero no se sabe
  qué dicen.
- En 345 distritos la capital tiene otro nombre que el distrito. Por ejemplo, Callería (250101)
  tiene por capital Pucallpa.
- **Sin coordenadas.** La fuente no trae latitud ni longitud. `eventos-trazabilidad` necesita
  centroides para geolocalizar un evento, así que por ahora sigue con su semilla de 28 distritos
  con coordenadas.

Los 28 distritos de las semillas que ya existían
(`services/eventos-trazabilidad/src/infrastructure/catalogo_inei.py` y
`data/generador/generador/catalogos.py`) coinciden con este catálogo en código, departamento,
provincia y distrito, si se ignoran las tildes.

## Actualizar el catálogo

1. Descarga de nuevo `UBIGEODISTRITOS.XLSX` desde la página del portal y guárdalo como CSV en
   `fuente/UBIGEODISTRITOS.csv`. Actualiza también el diccionario si cambió.
2. Ejecuta `python convertir.py`.
3. Si el INEI creó o fusionó distritos, la validación falla a propósito por los totales.
   Revisa los cambios y actualiza `DEPARTAMENTOS`, `PROVINCIAS` y `DISTRITOS` en `convertir.py`.
4. Actualiza en este README la fecha de descarga, las fechas del portal y los SHA-256.
