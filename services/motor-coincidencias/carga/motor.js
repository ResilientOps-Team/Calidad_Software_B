// Prueba de carga k6 sobre el motor de coincidencias (MOT-17).
//
// Dos escenarios a la vez contra el motor real:
//   comparar: ritmo constante de POST /api/v1/comparar; SLO p95 <= 300 ms, errores < 1 %.
//   agrupar:  POST /api/v1/agrupar con un lote grande en serie (un VU);
//             umbral p95 < 2 s con 10 000 registros (README, "Calidad").
// Un 503 con Retry-After en /agrupar es la respuesta de admision del contrato
// (respuesta Sobrecarga), no un error: se reintenta tras ese tiempo.
// Uso: services/motor-coincidencias/carga/correr-k6.sh (ver el README).
//
// Variables:
//   ATED_MOTOR_URL        URL del motor                      (por defecto http://localhost:8082)
//   ATED_K6_RPS           peticiones/s de comparar           (por defecto 50)
//   ATED_K6_DURACION      duracion de ambos escenarios       (por defecto 1m)
//   ATED_K6_LOTE          registros por lote de agrupar      (por defecto 10000)
//   ATED_K6_REPORTES      carpeta de los reportes            (por defecto ./reportes)

import http from "k6/http";
import { check, sleep } from "k6";
import { Counter, Trend } from "k6/metrics";

const MOTOR = (__ENV.ATED_MOTOR_URL || "http://localhost:8082").replace(/\/$/, "");
const RPS = parseInt(__ENV.ATED_K6_RPS || "50", 10);
const DURACION = __ENV.ATED_K6_DURACION || "1m";
const LOTE = parseInt(__ENV.ATED_K6_LOTE || "10000", 10);
const REPORTES = (__ENV.ATED_K6_REPORTES || "./reportes").replace(/\/$/, "");
const P95_COMPARAR_MS = 300;
const P95_AGRUPAR_MS = 2000;
const ERRORES_MAX = 0.01;

const CABECERAS = { "Content-Type": "application/json" };

// Duracion de los /agrupar atendidos (sin los 503 de admision ni las esperas).
const duracionAgrupar = new Trend("agrupar_duracion", true);
// Lotes con 200: si queda en 0 (todo fue 503), el p95 de arriba no mide nada y
// el reporte lo dice en vez de imprimir un 0.0 que parece que pasa.
const lotesAtendidos = new Counter("agrupar_atendidos");

export const options = {
  scenarios: {
    comparar: {
      executor: "constant-arrival-rate",
      exec: "comparar",
      rate: RPS,
      timeUnit: "1s",
      duration: DURACION,
      preAllocatedVUs: 20,
      maxVUs: 100,
    },
    agrupar: {
      executor: "constant-vus",
      exec: "agrupar",
      vus: 1,
      duration: DURACION,
    },
  },
  thresholds: {
    "http_req_duration{escenario:comparar}": [`p(95)<${P95_COMPARAR_MS}`],
    "http_req_failed{escenario:comparar}": [`rate<${ERRORES_MAX}`],
    agrupar_duracion: [`p(95)<${P95_AGRUPAR_MS}`],
    // Los 503 de admision no cuentan como fallo (se filtran en el codigo);
    // cualquier otro estado distinto de 200 si.
    "http_req_failed{escenario:agrupar}": [`rate<${ERRORES_MAX}`],
  },
  summaryTrendStats: ["avg", "min", "med", "p(90)", "p(95)", "max"],
};

// Como un padron real: personas casi todas distintas (silabas combinadas dan
// miles de nombres unicos, con acentos y Ñ) y ~5 % de duplicados con errata.
// Con pocos nombres repetidos miles de veces, cada bloque del blocking se
// vuelve cuadratico y la respuesta trae millones de pares: eso mide el peor
// caso patologico, no el servicio.
const SILABAS = ["Ma", "Jo", "Ro", "Ñu", "Pe", "Ka", "Lu", "Chi", "Gua", "Qui",
                 "Sa", "Ti", "Vi", "Yo", "Zu", "An", "Be", "Cé", "Do", "Es"];
const PATERNOS = ["Quispe", "Núñez", "de la Cruz", "Flores", "Mamani", "García",
                  "Condori", "Huamán", "Rojas", "Pérez", "Chávez", "Ccopa"];

function nombreUnico(i) {
  const a = SILABAS[i % SILABAS.length];
  const b = SILABAS[Math.floor(i / SILABAS.length) % SILABAS.length].toLowerCase();
  const c = SILABAS[Math.floor(i / (SILABAS.length * SILABAS.length)) % SILABAS.length].toLowerCase();
  return `${a}${b}${c}`;  // 8000 combinaciones distintas
}

function registro(prefijo, i) {
  // Cada 20.º registro duplica al anterior con una errata en el nombre: pares
  // reales para agrupar sin degenerar en bloques gigantes.
  const base = i % 20 === 19 ? i - 1 : i;
  let nombres = nombreUnico(base);
  if (base !== i) {
    nombres = nombres.slice(0, -1) + "x";
  }
  const r = {
    id: `${prefijo}${String(1000000 + i)}`,
    nombres,
    apellido_paterno: PATERNOS[(base * 7) % PATERNOS.length],
  };
  if (base % 3 !== 0) {
    r.apellido_materno = PATERNOS[(base * 13) % PATERNOS.length];
  }
  // Mitad del lote con fecha: ejercita el blocking inicial+año de agrupar.
  if (base % 2 === 0) {
    r.fecha_nacimiento = `19${50 + (base % 50)}-0${1 + (base % 9)}-1${base % 9}`;
  }
  return r;
}

// El lote de agrupar se arma una sola vez por VU, fuera de la medicion.
const CUERPO_AGRUPAR = JSON.stringify({
  umbral: 0.92,
  registros: Array.from({ length: LOTE }, (_, i) => registro("A", i)),
});

export function comparar() {
  const i = Math.floor(Math.random() * 100000);
  const cuerpo = JSON.stringify({ a: registro("A", i), b: registro("B", i + 1) });
  const res = http.post(`${MOTOR}/api/v1/comparar`, cuerpo, {
    headers: CABECERAS,
    tags: { escenario: "comparar" },
  });
  check(res, {
    "comparar 200": (r) => r.status === 200,
    "comparar trae total": (r) => r.status === 200 && r.json("total") !== undefined,
  });
}

export function agrupar() {
  const res = http.post(`${MOTOR}/api/v1/agrupar`, CUERPO_AGRUPAR, {
    headers: CABECERAS,
    tags: { escenario: "agrupar" },
    timeout: "60s",
    // La admision puede responder 503 con Retry-After: no es un fallo HTTP
    // para el umbral, se reintenta tras el tiempo indicado.
    responseCallback: http.expectedStatuses(200, 503),
  });
  if (res.status === 503) {
    const espera = parseInt(res.headers["Retry-After"] || "1", 10);
    sleep(espera);
    return;
  }
  check(res, {
    "agrupar 200": (r) => r.status === 200,
    "agrupar trae grupos": (r) => r.status === 200 && r.json("grupos") !== undefined,
  });
  if (res.status === 200) {
    duracionAgrupar.add(res.timings.duration);
    lotesAtendidos.add(1);
  }
}

export function handleSummary(datos) {
  const d = datos.metrics;
  const p95 = (m) => (d[m] ? d[m].values["p(95)"].toFixed(1) : "—");
  const tasa = (m) => (d[m] ? (d[m].values.rate * 100).toFixed(2) : "—");
  const atendidos = d.agrupar_atendidos ? d.agrupar_atendidos.values.count : 0;
  const lineaAgrupar =
    atendidos > 0
      ? `agrupar   p95 ${p95("agrupar_duracion")} ms (umbral < ${P95_AGRUPAR_MS})  errores ${tasa("http_req_failed{escenario:agrupar}")} %  (${atendidos} lotes)`
      : `agrupar   sin lotes atendidos: todo fue 503 de admision, no hay p95 que medir`;
  const lineas = [
    `Prueba de carga del motor (MOT-17) — ${new Date().toISOString()}`,
    `comparar: ${RPS} rps durante ${DURACION}; agrupar: lote de ${LOTE} en serie`,
    ``,
    `comparar  p95 ${p95("http_req_duration{escenario:comparar}")} ms (SLO <= ${P95_COMPARAR_MS})  errores ${tasa("http_req_failed{escenario:comparar}")} %`,
    lineaAgrupar,
    ``,
  ].join("\n");
  return {
    stdout: lineas,
    [`${REPORTES}/motor-k6.json`]: JSON.stringify(datos, null, 2),
    [`${REPORTES}/motor-k6.txt`]: lineas,
  };
}
