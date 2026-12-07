# Rendimiento de app-tablero (APP-18)

Evidencia de RNF-APP-04, RNF-APP-05 y RNF-APP-07
([requisitos de G5](../../../../docs/criterios-calidad-costos/requisitos-servicios/g5-app-tablero.md)).

| Requisito | Métrica | Umbral |
|-----------|---------|--------|
| RNF-APP-04 | Tiempo desde la navegación hasta `flutter-first-frame` (mediana de 5 corridas) | < 3 s |
| RNF-APP-05 | Bytes transferidos con la caché vacía (mediana de 5 corridas) | ≤ 5 MB (5 × 1024 × 1024 bytes) |
| RNF-APP-07 | Lighthouse *Accessibility* | ≥ 90 |

## Cómo se mide

Lo hace [`rendimiento/medir.mjs`](../../rendimiento/medir.mjs) con las condiciones de
"Cómo se mide el tiempo de carga" de los requisitos:

- **App:** la imagen de APP-12 (Nginx con gzip) en `http://localhost:8090/`.
- **Navegador:** Chrome headless y ventana de 1366 × 768. Cada corrida usa un contexto nuevo con
  la caché desactivada.
- **Red:** RTT de 40 ms y 10 Mbps, los valores del perfil *desktop* de Lighthouse (se leen de
  `desktopConfig` para no desfasarse si Lighthouse los cambia).
- **Primer frame:** el motor web de Flutter emite `flutter-first-frame` en `window` al pintar el
  primer frame. El script registra `performance.now()` en ese momento, es decir, el tiempo desde el
  inicio de la navegación.
- **Descarga:** suma de los bytes codificados (comprimidos, con cabeceras) de todas las respuestas
  hasta que la red queda inactiva 1 s después del primer frame, separados por origen. Si el build
  carga CanvasKit desde el CDN de Google (`www.gstatic.com`), también se cuenta, porque el usuario
  lo descarga igual.
- **Lighthouse:** una auditoría con el perfil *desktop*, categorías *Performance* y
  *Accessibility*. La nota de *Performance* es informativa: en una app que dibuja en un canvas, LCP
  y similares no reflejan cuándo está lista (por eso la métrica principal es el primer frame).
- **Accesibilidad:** `main.dart` activa el árbol de semántica con
  `SemanticsBinding.instance.ensureSemantics()`. Sin él, Flutter web no expone nada al DOM y
  Lighthouse no puede auditar la accesibilidad.

## Archivos

`npm run medir` escribe en esta carpeta:

| Archivo | Contenido |
|---------|-----------|
| `resumen.md` | Tabla de resultados por requisito y por corrida |
| `resultado.json` | Las mismas cifras, los umbrales usados y la versión de Chrome |
| `lighthouse.html` | Reporte completo de Lighthouse (se abre en el navegador) |

La CI genera los mismos archivos en cada PR que toca la app (artefacto `rendimiento-app-tablero`,
14 días). La copia de esta carpeta es la línea base que se presenta como evidencia: se actualiza
a mano cuando cambia algo que afecte la carga.

## Línea base

Pendiente: se registra con la primera medición sobre la imagen de `main`. Después, revisar si el
umbral de 5 MB de RNF-APP-05 se ajusta a la línea base, como pide el requisito.

| Fecha | Versión de la app | Primer frame (mediana) | Descarga (mediana) | Accessibility | Performance |
|-------|-------------------|-----------------------:|-------------------:|--------------:|------------:|
| — | — | — | — | — | — |

## Variables

| Variable | Por defecto | Para qué |
|----------|-------------|----------|
| `ATED_RENDIMIENTO_URL` | `http://localhost:8090/` | URL de la app |
| `ATED_RENDIMIENTO_CORRIDAS` | `5` | Corridas para la mediana |
| `ATED_RENDIMIENTO_SALIDA` | esta carpeta | Dónde se escriben los reportes |
| `ATED_UMBRAL_CARGA_MS` | `3000` | Umbral de RNF-APP-04 |
| `ATED_UMBRAL_DESCARGA_BYTES` | `5242880` | Umbral de RNF-APP-05 |
| `ATED_UMBRAL_ACCESIBILIDAD` | `90` | Umbral de RNF-APP-07 |
| `CHROME_PATH` | se busca Chrome o Chromium instalado | Ruta del navegador |
