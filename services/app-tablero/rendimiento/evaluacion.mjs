// Reglas de APP-18 sin E/S: umbrales, mediana, verificación y resumen en Markdown.
// Las prueba evaluacion.test.mjs con `node --test`.

export const MIB = 1024 * 1024;

/** Umbrales de RNF-APP-04, RNF-APP-05 y RNF-APP-07. */
export const UMBRALES_POR_DEFECTO = Object.freeze({
  cargaMs: 3000, // RNF-APP-04: < 3 s hasta el primer frame
  descargaBytes: 5 * MIB, // RNF-APP-05: ≤ 5 MB comprimidos con la caché vacía
  accesibilidad: 90, // RNF-APP-07: Lighthouse Accessibility ≥ 90
});

/**
 * Lee la configuración de las variables `ATED_*` (estándar de configuración del chasis).
 * @param {Record<string, string | undefined>} env
 */
export function leerConfiguracion(env) {
  return {
    url: env.ATED_RENDIMIENTO_URL || 'http://localhost:8090/',
    corridas: entero(env.ATED_RENDIMIENTO_CORRIDAS, 5, 'ATED_RENDIMIENTO_CORRIDAS'),
    umbrales: {
      cargaMs: entero(env.ATED_UMBRAL_CARGA_MS, UMBRALES_POR_DEFECTO.cargaMs, 'ATED_UMBRAL_CARGA_MS'),
      descargaBytes: entero(
        env.ATED_UMBRAL_DESCARGA_BYTES,
        UMBRALES_POR_DEFECTO.descargaBytes,
        'ATED_UMBRAL_DESCARGA_BYTES',
      ),
      accesibilidad: entero(
        env.ATED_UMBRAL_ACCESIBILIDAD,
        UMBRALES_POR_DEFECTO.accesibilidad,
        'ATED_UMBRAL_ACCESIBILIDAD',
      ),
    },
  };
}

function entero(valor, porDefecto, nombre) {
  if (valor === undefined || valor === '') return porDefecto;
  const numero = Number(valor);
  if (!Number.isInteger(numero) || numero <= 0) {
    throw new Error(`${nombre} debe ser un entero positivo (llegó "${valor}")`);
  }
  return numero;
}

/** Mediana de una lista no vacía de números. */
export function mediana(valores) {
  if (valores.length === 0) throw new Error('No hay valores para calcular la mediana');
  const ordenados = [...valores].sort((a, b) => a - b);
  const medio = Math.floor(ordenados.length / 2);
  return ordenados.length % 2 === 1
    ? ordenados[medio]
    : (ordenados[medio - 1] + ordenados[medio]) / 2;
}

/**
 * Compara las mediciones con los umbrales.
 * @param {{
 *   corridas: {primerFrameMs: number, bytesTransferidos: number}[],
 *   lighthouse: {rendimiento: number | null, accesibilidad: number | null},
 * }} medicion
 * @param {{cargaMs: number, descargaBytes: number, accesibilidad: number}} umbrales
 */
export function evaluar(medicion, umbrales) {
  const cargaMs = mediana(medicion.corridas.map((c) => c.primerFrameMs));
  const descargaBytes = mediana(medicion.corridas.map((c) => c.bytesTransferidos));
  const {accesibilidad} = medicion.lighthouse;

  const verificaciones = [
    {
      requisito: 'RNF-APP-04',
      nombre: 'Tiempo hasta el primer frame (mediana)',
      valor: `${Math.round(cargaMs)} ms`,
      umbral: `< ${umbrales.cargaMs} ms`,
      cumple: cargaMs < umbrales.cargaMs,
    },
    {
      requisito: 'RNF-APP-05',
      nombre: 'Descarga inicial con la caché vacía (mediana)',
      valor: formatearBytes(descargaBytes),
      umbral: `≤ ${formatearBytes(umbrales.descargaBytes)}`,
      cumple: descargaBytes <= umbrales.descargaBytes,
    },
    {
      requisito: 'RNF-APP-07',
      nombre: 'Lighthouse Accessibility',
      valor: accesibilidad === null ? 'sin dato' : String(accesibilidad),
      umbral: `≥ ${umbrales.accesibilidad}`,
      cumple: accesibilidad !== null && accesibilidad >= umbrales.accesibilidad,
    },
  ];

  return {
    cargaMs,
    descargaBytes,
    accesibilidad,
    rendimiento: medicion.lighthouse.rendimiento,
    verificaciones,
    cumple: verificaciones.every((v) => v.cumple),
  };
}

export function formatearBytes(bytes) {
  return `${(bytes / MIB).toFixed(2)} MB`;
}

/**
 * Resumen legible para el README de evidencias y el resumen del job de CI.
 * @param {ReturnType<typeof evaluar>} evaluacion
 * @param {{url: string, fecha: string, navegador: string, corridas: {primerFrameMs: number, bytesTransferidos: number, bytesPorOrigen: Record<string, number>}[]}} contexto
 */
export function resumenMarkdown(evaluacion, contexto) {
  const marca = (cumple) => (cumple ? '✅' : '❌');
  const lineas = [
    `## Rendimiento de app-tablero (APP-18) ${marca(evaluacion.cumple)}`,
    '',
    `- **URL:** ${contexto.url}`,
    `- **Fecha:** ${contexto.fecha}`,
    `- **Navegador:** ${contexto.navegador}`,
    `- **Lighthouse Performance:** ${evaluacion.rendimiento ?? 'sin dato'} (informativo)`,
    '',
    '| Requisito | Métrica | Valor | Umbral | |',
    '|-----------|---------|------:|-------:|:-:|',
    ...evaluacion.verificaciones.map(
      (v) => `| ${v.requisito} | ${v.nombre} | ${v.valor} | ${v.umbral} | ${marca(v.cumple)} |`,
    ),
    '',
    '### Corridas',
    '',
    '| # | Primer frame | Descarga | Por origen |',
    '|--:|-------------:|---------:|------------|',
    ...contexto.corridas.map(
      (c, i) =>
        `| ${i + 1} | ${Math.round(c.primerFrameMs)} ms | ${formatearBytes(c.bytesTransferidos)} | ${Object.entries(
          c.bytesPorOrigen,
        )
          .map(([origen, bytes]) => `${origen}: ${formatearBytes(bytes)}`)
          .join('<br>')} |`,
    ),
    '',
  ];
  return lineas.join('\n');
}
