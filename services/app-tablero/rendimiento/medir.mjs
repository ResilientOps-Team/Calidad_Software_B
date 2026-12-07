// APP-18 · Mide el tiempo de carga, la descarga inicial y la accesibilidad de app-tablero.
//
// Condiciones (docs/criterios-calidad-costos/requisitos-servicios/g5-app-tablero.md,
// "Cómo se mide el tiempo de carga"):
//   - la app servida por su imagen Nginx (APP-12), con compresión;
//   - Chrome headless, caché vacía (un contexto nuevo por corrida), ventana de 1366 × 768;
//   - red del perfil desktop de Lighthouse (RTT y ancho de banda de `desktopConfig`);
//   - métrica principal: tiempo desde la navegación hasta el evento `flutter-first-frame`,
//     que el motor web de Flutter emite al pintar el primer frame;
//   - 5 corridas y la mediana, más un reporte de Lighthouse (Performance y Accessibility).
//
// Uso: npm run medir   (con la app levantada en ATED_RENDIMIENTO_URL, por defecto :8090)
// Sale con 0 si cumple los umbrales, 1 si no los cumple y 2 si la medición falla.

import {existsSync} from 'node:fs';
import {appendFile, mkdir, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

import lighthouse, {desktopConfig} from 'lighthouse';
import puppeteer from 'puppeteer-core';

import {evaluar, leerConfiguracion, resumenMarkdown} from './evaluacion.mjs';

const AQUI = path.dirname(fileURLToPath(import.meta.url));
const VENTANA = {width: 1366, height: 768};
const ESPERA_PRIMER_FRAME_MS = 30_000;

const RUTAS_CHROME = [
  '/usr/bin/google-chrome',
  '/usr/bin/google-chrome-stable',
  '/usr/bin/chromium',
  '/usr/bin/chromium-browser',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
];

function rutaChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const encontrada = RUTAS_CHROME.find((ruta) => existsSync(ruta));
  if (!encontrada) {
    throw new Error('No se encontró Chrome: indica su ruta en la variable CHROME_PATH');
  }
  return encontrada;
}

/** Una corrida con la caché vacía: tiempo hasta el primer frame y bytes por origen. */
async function medirCorrida(navegador, url) {
  const contexto = await navegador.createBrowserContext();
  try {
    const pagina = await contexto.newPage();
    await pagina.setViewport(VENTANA);

    const cdp = await pagina.createCDPSession();
    await cdp.send('Network.enable');
    await cdp.send('Network.setCacheDisabled', {cacheDisabled: true});
    const {rttMs, throughputKbps} = desktopConfig.settings.throttling;
    await cdp.send('Network.emulateNetworkConditions', {
      offline: false,
      latency: rttMs,
      downloadThroughput: (throughputKbps * 1024) / 8,
      uploadThroughput: (throughputKbps * 1024) / 8,
    });

    const origenPorPeticion = new Map();
    const bytesPorOrigen = {};
    cdp.on('Network.responseReceived', ({requestId, response}) => {
      origenPorPeticion.set(requestId, new URL(response.url).origin);
    });
    cdp.on('Network.loadingFinished', ({requestId, encodedDataLength}) => {
      const origen = origenPorPeticion.get(requestId) ?? 'otro';
      bytesPorOrigen[origen] = (bytesPorOrigen[origen] ?? 0) + encodedDataLength;
    });

    // performance.now() cuenta desde el inicio de la navegación del documento.
    await pagina.evaluateOnNewDocument(() => {
      window.addEventListener(
        'flutter-first-frame',
        () => {
          window.__atedPrimerFrameMs = performance.now();
        },
        {once: true},
      );
    });

    await pagina.goto(url, {waitUntil: 'domcontentloaded'});
    try {
      await pagina.waitForFunction(() => window.__atedPrimerFrameMs !== undefined, {
        timeout: ESPERA_PRIMER_FRAME_MS,
        polling: 50,
      });
    } catch {
      throw new Error(
        `La app no emitió flutter-first-frame en ${ESPERA_PRIMER_FRAME_MS / 1000} s (${url})`,
      );
    }
    const primerFrameMs = await pagina.evaluate(() => window.__atedPrimerFrameMs);

    // Lo que se descarga justo después del primer frame (fuentes, imágenes) también es parte
    // de la descarga inicial de RNF-APP-05.
    await pagina.waitForNetworkIdle({idleTime: 1000, timeout: 15_000}).catch(() => {});

    const bytesTransferidos = Object.values(bytesPorOrigen).reduce((a, b) => a + b, 0);
    return {primerFrameMs, bytesTransferidos, bytesPorOrigen};
  } finally {
    await contexto.close();
  }
}

/** Reporte de Lighthouse con el perfil desktop: Performance y Accessibility. */
async function auditarConLighthouse(navegador, url) {
  const contexto = await navegador.createBrowserContext();
  try {
    const pagina = await contexto.newPage();
    const resultado = await lighthouse(
      url,
      {output: 'html', logLevel: 'error', onlyCategories: ['performance', 'accessibility']},
      desktopConfig,
      pagina,
    );
    if (!resultado) throw new Error('Lighthouse no devolvió resultado');
    const puntaje = (categoria) => {
      const score = resultado.lhr.categories[categoria]?.score;
      return typeof score === 'number' ? Math.round(score * 100) : null;
    };
    return {
      rendimiento: puntaje('performance'),
      accesibilidad: puntaje('accessibility'),
      html: resultado.report,
      errores: resultado.lhr.runtimeError ? [resultado.lhr.runtimeError.message] : [],
    };
  } finally {
    await contexto.close();
  }
}

async function principal() {
  const config = leerConfiguracion(process.env);
  const salida = path.resolve(
    process.env.ATED_RENDIMIENTO_SALIDA || path.join(AQUI, '..', 'docs', 'rendimiento'),
  );
  await mkdir(salida, {recursive: true});

  const navegador = await puppeteer.launch({
    executablePath: rutaChrome(),
    headless: true,
    defaultViewport: VENTANA,
    // En los runners de GitHub el sandbox de Chrome no puede crear user namespaces.
    args: [
      `--window-size=${VENTANA.width},${VENTANA.height}`,
      ...(process.env.CI ? ['--no-sandbox'] : []),
    ],
  });

  try {
    const versionNavegador = await navegador.version();
    console.log(`Midiendo ${config.url} con ${versionNavegador} (${config.corridas} corridas)`);

    const corridas = [];
    for (let i = 1; i <= config.corridas; i++) {
      const corrida = await medirCorrida(navegador, config.url);
      console.log(
        `  corrida ${i}: primer frame ${Math.round(corrida.primerFrameMs)} ms, ` +
          `${(corrida.bytesTransferidos / 1024).toFixed(0)} KiB`,
      );
      corridas.push(corrida);
    }

    console.log('Ejecutando Lighthouse (perfil desktop)…');
    const auditoria = await auditarConLighthouse(navegador, config.url);
    for (const error of auditoria.errores) console.warn(`  Lighthouse: ${error}`);

    const evaluacion = evaluar(
      {corridas, lighthouse: {rendimiento: auditoria.rendimiento, accesibilidad: auditoria.accesibilidad}},
      config.umbrales,
    );
    const contexto = {
      url: config.url,
      fecha: new Date().toISOString(),
      navegador: versionNavegador,
      corridas,
    };
    const resumen = resumenMarkdown(evaluacion, contexto);

    await writeFile(path.join(salida, 'lighthouse.html'), auditoria.html);
    await writeFile(
      path.join(salida, 'resultado.json'),
      `${JSON.stringify({...contexto, umbrales: config.umbrales, evaluacion}, null, 2)}\n`,
    );
    await writeFile(path.join(salida, 'resumen.md'), resumen);
    if (process.env.GITHUB_STEP_SUMMARY) {
      await appendFile(process.env.GITHUB_STEP_SUMMARY, `${resumen}\n`);
    }

    console.log(`\n${resumen}`);
    console.log(`Reportes en ${salida}`);
    return evaluacion.cumple ? 0 : 1;
  } finally {
    await navegador.close();
  }
}

principal().then(
  (codigo) => {
    process.exitCode = codigo;
  },
  (error) => {
    console.error(`La medición falló: ${error.message}`);
    process.exitCode = 2;
  },
);
