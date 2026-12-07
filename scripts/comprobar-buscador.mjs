// Uso: node scripts/comprobar-buscador.mjs /ruta/al/sitio-compilado
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { createContext, runInContext } from "node:vm";

const site = resolve(process.argv[2]);
const html = readFileSync(resolve(site, "index.html"), "utf8");
const { search } = JSON.parse(html.match(/<script id="__config"[^>]*>([\s\S]*?)<\/script>/)[1]);
const worker = resolve(site, search);
const index = JSON.parse(readFileSync(resolve(site, "search/search_index.json"), "utf8"));

// Execute the exact worker referenced by the generated HTML, including Lunr.
const events = new EventTarget();
let reply;
const context = createContext({
  console,
  addEventListener: events.addEventListener.bind(events),
  postMessage: (message) => reply(message),
  importScripts: (...paths) => {
    for (const path of paths) load(resolve(dirname(worker), path));
  },
});
context.self = context;
function load(path) {
  runInContext(readFileSync(path, "utf8"), context, { filename: path });
}
function send(data) {
  return new Promise((done) => {
    reply = done;
    events.dispatchEvent(new MessageEvent("message", { data }));
  });
}
async function query(data) {
  const response = await send({ type: 2, data });
  assert.equal(response.type, 3);
  return JSON.parse(JSON.stringify(response.data.items)).flat();
}

load(worker);
const ready = await send({ type: 0, data: { ...index, options: { suggest: false } } });
assert.equal(ready.type, 1);

for (const [accented, plain] of [
  ["álgebra", "algebra"],
  ["cálculo", "calculo"],
  ["física", "fisica"],
  ["teoría de galois", "teoria de galois"],
]) {
  const results = await query(accented);
  assert.ok(results.length, `Sin resultados para ${accented}`);
  for (const variant of [plain, plain.toUpperCase(), accented.toUpperCase(), accented.normalize("NFD")]) {
    assert.deepEqual(await query(variant), results, `Resultados distintos para ${variant}`);
  }
  assert.ok(results.some(({ title, text }) => [title, text].some(
    (field) => field.replace(/<[^>]*>/g, "").toLowerCase().includes(accented),
  )), `No aparece el texto original para ${accented}`);
  assert.ok(results.some(({ title, text }) => [title, text].some(
    (field) => field.toLowerCase().includes(`<mark>${accented.split(" ")[0]}`),
  )), `No se resalta el término con su tilde para ${accented}`);
  console.log(`OK: ${accented} / ${plain} (${results.length} resultados, mismas coincidencias y orden)`);
}

const textOf = (html) => html.replace(/<[^>]*>/g, "");
const folders = index.docs.filter(({ wikiCourse, location }) => wikiCourse && location.startsWith("https://drive.google.com/"));
const folderIDs = folders.map(({ location }) => new URL(location).pathname);
assert.equal(new Set(folderIDs).size, folders.length, "Carpetas de Drive duplicadas");

const [calculo] = await query("calculo i");
assert.equal(textOf(calculo.title), "Cálculo I");
assert.match(calculo.location, /^https:\/\/drive\.google\.com\/drive\/folders\//);
assert.match(calculo.text, /Malla 2021 · Semestre 1; Malla 2025 · Semestre 1/);
assert.equal(calculo.score, Math.max(...(await query("calculo i")).map(({ score }) => score)),
  "La mejor coincidencia visible también debe ganar al pulsar Enter");

const [galois] = await query("TEORIA DE GALOIS");
assert.equal(textOf(galois.title), "Teoría de Galois");
assert.match(galois.text, /Recursos complementarios · Licenciatura en Matemáticas · Álgebra/);

const [electivo] = await query("ecuaciones diferenciales parciales y aplicaciones i");
assert.equal(textOf(electivo.title), "Ecuaciones Diferenciales Parciales y Aplicaciones I");
assert.match(electivo.text, /electivos obligatorios/);

const alias = folders.find(({ title }) => title === "Elementos Finitos / Análisis Numérico III");
assert.ok(alias, "No se conservaron ambos nombres de la carpeta compartida");
for (const name of ["elementos finitos", "analisis numerico iii"]) {
  const [result] = await query(name);
  assert.equal(result.location, alias.location);
}

const [economia] = await query("economia");
assert.equal(textOf(economia.title), "Economía");
assert.match(economia.location, /^a12[15]\/$/);
assert.match(economia.text, /Sin material disponible/);

for (const [name, location] of [
  ["malla 2025", "a125/"],
  ["electivos", "electivos/"],
  ["recursos complementarios", "ot/"],
]) {
  const [page] = await query(name);
  assert.equal(page.location, location);
  assert.equal(page.wikiCourse, undefined);
}
console.log("OK: prioridad de asignaturas, contexto, carpetas agrupadas y páginas generales");
