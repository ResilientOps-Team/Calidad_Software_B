// Prueba de carga k6 sobre el gateway de ATED-Perú (PLT-25).
//
// Reparte un ritmo constante de peticiones entre los endpoints elegidos y reporta, por
// endpoint, p95 y tasa de errores contra el SLO (p95 ≤ 300 ms, errores < 1 %).
// Uso: deploy/carga/correr-k6.sh (ver deploy/carga/README.md)
//
// Variables:
//   ATED_GATEWAY_URL  URL del gateway             (por defecto http://gateway:8080)
//   ATED_K6_ENDPOINTS endpoints separados por coma (por defecto ping,indicadores,registrar-evento)
//   ATED_K6_RPS       peticiones por segundo       (por defecto 20)
//   ATED_K6_DURACION  duración                     (por defecto 1m)
//   ATED_K6_REPORTES  carpeta de los reportes      (por defecto /reportes)

import http from "k6/http";
import { check } from "k6";

const GATEWAY = (__ENV.ATED_GATEWAY_URL || "http://gateway:8080").replace(/\/$/, "");
const RPS = parseInt(__ENV.ATED_K6_RPS || "20", 10);
const DURACION = __ENV.ATED_K6_DURACION || "1m";
const REPORTES = (__ENV.ATED_K6_REPORTES || "/reportes").replace(/\/$/, "");
const P95_MS = 300;
const ERRORES_MAX = 0.01;

const EVENTO = JSON.stringify({
  tipo: "administracion_medicamento",
  medicamento: "aspirina 100 mg",
  profesional_id: "CMP-012345",
  especialidad: "medicina general",
  lat: -15.8402,
  lon: -70.0219,
  timestamp: "2026-11-30T09:15:00-05:00",
});

// CSV pequeño del MINAGRI para `importar` (PAD-24), con el formato del generador
// (data/generador/muestra/minagri_productores.csv). La fila 3 es la fila 1 sin DNI y sin tildes:
// con la misma fecha de nacimiento y sin DNI, el padrón no puede unirlas por DNI y tiene que
// llamar a `POST /api/v1/agrupar` del motor (interno). Con eso el motor también queda bajo carga durante el simulacro (acción 6 del
// postmortem del 2026-12-07).
const CSV_IMPORTACION = [
  "CODIGO;NRO_DOCUMENTO;APELLIDOS;NOMBRES;FEC_NACIMIENTO;DEPARTAMENTO;PROVINCIA;DISTRITO;CULTIVO;HECTAREAS;CELULAR;CORREO",
  "MINAGRI-0000021;97700199;QUISPE IBÁÑEZ;SOFÍA INÉS;08/06/1985;LA LIBERTAD;TRUJILLO;TRUJILLO;ARROZ;3,67;962172239;sofia.quispe.187@ated.test",
  "MINAGRI-0000049;78932180;MAMANI QUISPE;CARLOS;03/06/1965;PUNO;PUNO;PUNO;PAPA;2,60;918503171;carlos.mamani.165@ated.test",
  "MINAGRI-0000080;;QUISPE IBANEZ;SOFIA;08/06/1985;LA LIBERTAD;TRUJILLO;TRUJILLO;ARROZ;3,67;962172239;sofia.quispe.187@ated.test",
  "MINAGRI-0000001;01028718;CHAVEZ MEDINA;CELIA;23/09/2004;APURÍMAC;ABANCAY;ABANCAY;PALTA;3,76;922952744;celia.chavez.163@ated.test",
  "",
].join("\n");

// Catálogo de endpoints (sección 2.2 de la arquitectura). `esperados`: códigos que no son error.
// `multipart`: función que arma el cuerpo multipart/form-data (k6 pone el Content-Type con el boundary).
// En `importar`, 202 (motor caído, importación pendiente) es una respuesta válida del contrato.
const CATALOGO = {
  ping: { metodo: "GET", ruta: "/ping", esperados: [200], publico: true },
  indicadores: { metodo: "GET", ruta: "/api/v1/indicadores?nivel=region", esperados: [200] },
  "registrar-evento": { metodo: "POST", ruta: "/api/v1/eventos", cuerpo: EVENTO, esperados: [201] },
  ciudadano: { metodo: "GET", ruta: "/api/v1/ciudadanos?dni=00000001", esperados: [200, 404] },
  productores: { metodo: "GET", ruta: "/api/v1/productores?cultivo=fresa&region=AREQUIPA", esperados: [200] },
  "calidad-datos": { metodo: "GET", ruta: "/api/v1/calidad-datos", esperados: [200] },
  importar: {
    metodo: "POST",
    ruta: "/api/v1/importaciones",
    multipart: () => ({
      archivo: http.file(CSV_IMPORTACION, "minagri-carga.csv", "text/csv"),
      fuente: "MINAGRI",
    }),
    esperados: [201, 202],
  },
};

const ELEGIDOS = (__ENV.ATED_K6_ENDPOINTS || "ping,indicadores,registrar-evento")
  .split(",")
  .map((nombre) => nombre.trim())
  .filter((nombre) => nombre.length > 0);

for (const nombre of ELEGIDOS) {
  if (!CATALOGO[nombre]) {
    throw new Error(`Endpoint desconocido: ${nombre}. Disponibles: ${Object.keys(CATALOGO).join(", ")}`);
  }
}

// Un umbral por endpoint: además de cortar la prueba con código 99 si no se cumple el SLO,
// hace que k6 calcule las métricas separadas por endpoint para el reporte.
const umbrales = {};
for (const nombre of ELEGIDOS) {
  umbrales[`http_req_duration{endpoint:${nombre}}`] = [`p(95)<${P95_MS}`];
  umbrales[`http_req_failed{endpoint:${nombre}}`] = [`rate<${ERRORES_MAX}`];
}

export const options = {
  scenarios: {
    carga: {
      executor: "constant-arrival-rate",
      rate: RPS,
      timeUnit: "1s",
      duration: DURACION,
      preAllocatedVUs: Math.max(10, RPS),
      maxVUs: Math.max(50, RPS * 5),
    },
  },
  thresholds: umbrales,
  summaryTrendStats: ["avg", "med", "p(90)", "p(95)", "p(99)", "max"],
};

export function setup() {
  const respuesta = http.post(
    `${GATEWAY}/auth/token`,
    JSON.stringify({ usuario: "k6", rol: "operador" }),
    { headers: { "Content-Type": "application/json" }, tags: { endpoint: "setup" } },
  );
  const token = respuesta.status === 200 ? respuesta.json("access_token") : null;
  console.log(token ? "Token de desarrollo obtenido" : "El gateway no emite tokens: se envía sin token");
  return { token };
}

function traceparent() {
  const hex = (n) => Array.from({ length: n }, () => Math.floor(Math.random() * 16).toString(16)).join("");
  return `00-${hex(32)}-${hex(16)}-01`;
}

export default function (datos) {
  const nombre = ELEGIDOS[__ITER % ELEGIDOS.length];
  const endpoint = CATALOGO[nombre];
  const cabeceras = { traceparent: traceparent() };
  if (!endpoint.multipart) {
    cabeceras["Content-Type"] = "application/json";
  }
  if (datos.token && !endpoint.publico) {
    cabeceras.Authorization = `Bearer ${datos.token}`;
  }
  const cuerpo = endpoint.multipart ? endpoint.multipart() : endpoint.cuerpo || null;
  const respuesta = http.request(endpoint.metodo, `${GATEWAY}${endpoint.ruta}`, cuerpo, {
    headers: cabeceras,
    tags: { endpoint: nombre },
    responseCallback: http.expectedStatuses(...endpoint.esperados),
  });
  check(respuesta, { [`${nombre}: código esperado`]: (r) => endpoint.esperados.includes(r.status) }, { endpoint: nombre });
}

// ---------------------------------------------------------------------------- Reporte

function valor(metricas, nombre, clave) {
  const metrica = metricas[nombre];
  return metrica && metrica.values && metrica.values[clave] !== undefined ? metrica.values[clave] : null;
}

function filas(data) {
  return ELEGIDOS.map((nombre) => {
    const p95 = valor(data.metrics, `http_req_duration{endpoint:${nombre}}`, "p(95)");
    const errores = valor(data.metrics, `http_req_failed{endpoint:${nombre}}`, "rate");
    const endpoint = CATALOGO[nombre];
    return {
      endpoint: nombre,
      peticion: `${endpoint.metodo} ${endpoint.ruta}`,
      p95_ms: p95,
      p99_ms: valor(data.metrics, `http_req_duration{endpoint:${nombre}}`, "p(99)"),
      tasa_errores: errores,
      cumple_p95: p95 !== null && p95 < P95_MS,
      cumple_errores: errores !== null && errores < ERRORES_MAX,
    };
  });
}

const ms = (x) => (x === null ? "—" : `${x.toFixed(1)} ms`);
const pct = (x) => (x === null ? "—" : `${(x * 100).toFixed(2)} %`);
const marca = (ok) => (ok ? "✅" : "❌");

function markdown(resultado) {
  const lineas = [
    "# Reporte de carga k6 · gateway ATED-Perú (PLT-25)",
    "",
    `- Fecha: ${resultado.fecha}`,
    `- Gateway: ${resultado.gateway}`,
    `- Ritmo: ${resultado.rps} peticiones/s durante ${resultado.duracion} (${resultado.total_peticiones} peticiones)`,
    `- SLO: p95 < ${P95_MS} ms y tasa de errores < ${ERRORES_MAX * 100} % por endpoint`,
    "",
    "| Endpoint | Petición | p95 | p99 | Errores | p95 OK | Errores OK |",
    "|----------|----------|----:|----:|--------:|:------:|:----------:|",
  ];
  for (const f of resultado.endpoints) {
    lineas.push(
      `| ${f.endpoint} | \`${f.peticion}\` | ${ms(f.p95_ms)} | ${ms(f.p99_ms)} | ${pct(f.tasa_errores)} ` +
        `| ${marca(f.cumple_p95)} | ${marca(f.cumple_errores)} |`,
    );
  }
  lineas.push("", `**Resultado: ${resultado.cumple_slo ? "cumple el SLO ✅" : "no cumple el SLO ❌"}**`, "");
  return lineas.join("\n");
}

export function handleSummary(data) {
  const endpoints = filas(data);
  const resultado = {
    fecha: new Date().toISOString(),
    gateway: GATEWAY,
    rps: RPS,
    duracion: DURACION,
    total_peticiones: valor(data.metrics, "http_reqs", "count"),
    endpoints,
    cumple_slo: endpoints.every((f) => f.cumple_p95 && f.cumple_errores),
  };
  const texto = markdown(resultado);
  return {
    stdout: `\n${texto}\n`,
    [`${REPORTES}/k6-resumen.md`]: texto,
    [`${REPORTES}/k6-resumen.json`]: JSON.stringify(resultado, null, 2),
  };
}
