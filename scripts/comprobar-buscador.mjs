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
