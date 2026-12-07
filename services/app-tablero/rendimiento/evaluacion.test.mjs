import assert from 'node:assert/strict';
import {describe, it} from 'node:test';

import {
  MIB,
  UMBRALES_POR_DEFECTO,
  evaluar,
  formatearBytes,
  leerConfiguracion,
  mediana,
  resumenMarkdown,
} from './evaluacion.mjs';

const corrida = (primerFrameMs, bytesTransferidos) => ({
  primerFrameMs,
  bytesTransferidos,
  bytesPorOrigen: {'http://localhost:8090': bytesTransferidos},
});

describe('mediana', () => {
  it('toma el valor central con una cantidad impar', () => {
    assert.equal(mediana([5, 1, 3]), 3);
  });

  it('promedia los dos centrales con una cantidad par', () => {
    assert.equal(mediana([4, 1, 3, 2]), 2.5);
  });

  it('no altera la lista original', () => {
    const valores = [3, 1, 2];
    mediana(valores);
    assert.deepEqual(valores, [3, 1, 2]);
  });

  it('falla sin valores', () => {
    assert.throws(() => mediana([]), /No hay valores/);
  });
});

describe('leerConfiguracion', () => {
  it('usa los umbrales de los requisitos por defecto', () => {
    const config = leerConfiguracion({});
    assert.equal(config.url, 'http://localhost:8090/');
    assert.equal(config.corridas, 5);
    assert.deepEqual(config.umbrales, UMBRALES_POR_DEFECTO);
  });

  it('lee las variables ATED_*', () => {
    const config = leerConfiguracion({
      ATED_RENDIMIENTO_URL: 'http://app:8090/',
      ATED_RENDIMIENTO_CORRIDAS: '3',
      ATED_UMBRAL_CARGA_MS: '2500',
      ATED_UMBRAL_DESCARGA_BYTES: '4000000',
      ATED_UMBRAL_ACCESIBILIDAD: '95',
    });
    assert.equal(config.url, 'http://app:8090/');
    assert.equal(config.corridas, 3);
    assert.deepEqual(config.umbrales, {cargaMs: 2500, descargaBytes: 4000000, accesibilidad: 95});
  });

  it('rechaza valores que no son enteros positivos', () => {
    assert.throws(() => leerConfiguracion({ATED_RENDIMIENTO_CORRIDAS: 'cinco'}), /entero positivo/);
    assert.throws(() => leerConfiguracion({ATED_UMBRAL_CARGA_MS: '0'}), /entero positivo/);
  });
});

describe('evaluar', () => {
  const lighthouse = {rendimiento: 97, accesibilidad: 100};

  it('cumple cuando todas las medianas están dentro de los umbrales', () => {
    const resultado = evaluar(
      {corridas: [corrida(900, 2 * MIB), corrida(1100, 2 * MIB), corrida(5000, 2 * MIB)], lighthouse},
      UMBRALES_POR_DEFECTO,
    );
    assert.equal(resultado.cargaMs, 1100);
    assert.equal(resultado.cumple, true);
  });

  it('usa la mediana: una corrida lenta no basta para fallar', () => {
    const resultado = evaluar(
      {corridas: [corrida(1000, MIB), corrida(9000, MIB), corrida(1200, MIB)], lighthouse},
      UMBRALES_POR_DEFECTO,
    );
    assert.equal(resultado.cumple, true);
  });

  it('falla si la carga llega a 3 s (el umbral es estricto)', () => {
    const resultado = evaluar({corridas: [corrida(3000, MIB)], lighthouse}, UMBRALES_POR_DEFECTO);
    assert.equal(resultado.verificaciones[0].cumple, false);
    assert.equal(resultado.cumple, false);
  });

  it('acepta una descarga exactamente en el umbral y falla por encima', () => {
    const justo = evaluar({corridas: [corrida(1000, 5 * MIB)], lighthouse}, UMBRALES_POR_DEFECTO);
    const encima = evaluar({corridas: [corrida(1000, 5 * MIB + 1)], lighthouse}, UMBRALES_POR_DEFECTO);
    assert.equal(justo.verificaciones[1].cumple, true);
    assert.equal(encima.verificaciones[1].cumple, false);
  });

  it('falla si la accesibilidad baja de 90 o no hay dato', () => {
    const baja = evaluar(
      {corridas: [corrida(1000, MIB)], lighthouse: {rendimiento: 90, accesibilidad: 89}},
      UMBRALES_POR_DEFECTO,
    );
    const sinDato = evaluar(
      {corridas: [corrida(1000, MIB)], lighthouse: {rendimiento: null, accesibilidad: null}},
      UMBRALES_POR_DEFECTO,
    );
    assert.equal(baja.cumple, false);
    assert.equal(sinDato.verificaciones[2].valor, 'sin dato');
    assert.equal(sinDato.cumple, false);
  });
});

describe('resumenMarkdown', () => {
  it('incluye cada requisito, cada corrida y el resultado global', () => {
    const corridas = [corrida(1000, MIB), corrida(1200, MIB)];
    const evaluacion = evaluar(
      {corridas, lighthouse: {rendimiento: 95, accesibilidad: 92}},
      UMBRALES_POR_DEFECTO,
    );
    const texto = resumenMarkdown(evaluacion, {
      url: 'http://localhost:8090/',
      fecha: '2026-12-07T14:00:00Z',
      navegador: 'Chrome 158',
      corridas,
    });
    assert.match(texto, /APP-18\) ✅/);
    for (const requisito of ['RNF-APP-04', 'RNF-APP-05', 'RNF-APP-07']) {
      assert.match(texto, new RegExp(requisito));
    }
    assert.match(texto, /\| 2 \| 1200 ms \| 1\.00 MB \|/);
  });
});

describe('formatearBytes', () => {
  it('expresa los bytes en MB con dos decimales', () => {
    assert.equal(formatearBytes(1.5 * MIB), '1.50 MB');
  });
});
