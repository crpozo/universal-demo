// Comprueba que cada letrero se pueda leer: tiempo visible frente a 1,2 s por cada tres palabras. node lectura.cjs
const { chromium } = require('/opt/node22/lib/node_modules/playwright'), fs = require('fs'), A = __dirname, T = JSON.parse(fs.readFileSync(A + '/tiempos.json')), D = JSON.parse(fs.readFileSync(A + '/datos.json'));
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1920, height: 1080 } }); await p.goto('file://' + A + '/graficos.html'); await p.evaluate(([a, d]) => carga(a, d), [T, D]);
  const r = await p.evaluate(dur => { const v = {}; for (let t = 0; t < dur; t += 1 / 12) { pinta('capa', t); const vis = new Set, w = document.createTreeWalker(document.getElementById('r'), NodeFilter.SHOW_TEXT); while (w.nextNode()) { const n = w.currentNode, x = n.textContent.trim(); if (!/[a-záéíóú0-9]/i.test(x)) continue; let o = 1, e = n.parentElement; while (e && e.id !== 'r') { o *= +getComputedStyle(e).opacity; e = e.parentElement } if (o > .5) vis.add(x) } for (const x of vis) (v[x] ??= []).push(t) } return v }, T.duracion);
  const plano = t => T.planos.filter(q => t >= q[1] - 1e-4).pop()[0]; let mal = 0;
  for (const [x, ts] of Object.entries(r)) { let a = ts[0], ant = a; const tr = []; for (const t of ts.slice(1).concat(1e9)) { if (t - ant > .2) { tr.push([a, ant]); a = t } ant = t } for (const [a, z] of tr) { const d = z - a + 1 / 12, pide = 1.2 * Math.max(1, x.split(/\s+/).length / 3); if (d < pide && !/^[\d.]+$/.test(x)) { mal++; console.log(plano(a), a.toFixed(1), `"${x}"`, `${d.toFixed(1)} s; pide ${pide.toFixed(1)}`) } } }
  const w = r[D.cierre.web], dw = w ? w.at(-1) - w[0] + 1 / 12 : 0, dl = T.duracion - T.frases.F20.entra - .2; console.log(`cierre: ${D.cierre.web} ${dw.toFixed(1)} s (mínimo 2), logo ${dl.toFixed(1)} s (mínimo 2,5)${dw < 2 || dl < 2.5 ? '  CORTO: subir COLA en voz.py' : ''}`);
  console.log(mal ? mal + ' letreros cortos' : 'todos se alcanzan a leer'); await b.close();
})();
