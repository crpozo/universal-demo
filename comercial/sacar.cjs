// Dibuja los gráficos: node sacar.cjs [capa|movil|hojas|etiquetas ...] [--rango a b] [--ver t1 t2 ... ]
// Deja graficos/capa/0000.png (con transparencia; si el cuadro no lleva nada, no hay archivo), graficos/movil/0000.jpg, graficos/{pedido,factura}/ y graficos/etiquetas/.
const { chromium } = require('/opt/node22/lib/node_modules/playwright'), fs = require('fs'), path = require('path');
const A = __dirname, G = path.join(A, 'graficos'), T = JSON.parse(fs.readFileSync(A + '/tiempos.json')), D = JSON.parse(fs.readFileSync(A + '/datos.json')), FPS = T.fps, N = Math.round(T.duracion * FPS);
const v = process.argv.slice(2), iv = v.indexOf('--ver'), ir = v.indexOf('--rango'), modos = v.filter(x => /^[a-z]/.test(x)), todo = !modos.length, PL = n => { const i = T.planos.findIndex(p => p[0] === n); return [T.planos[i][1], i + 1 < T.planos.length ? T.planos[i + 1][1] : T.duracion] };
const tam = { capa: [1920, 1080], movil: [780, 1690], pedido: [1240, 1754], factura: [1240, 1754], nota: [1300, 2040], etiquetas: [900, 200] }, c4 = k => String(k).padStart(4, '0');
(async () => {
  const b = await chromium.launch();
  const abre = async (m) => { const p = await b.newPage({ viewport: { width: tam[m][0], height: tam[m][1] }, deviceScaleFactor: m === 'etiquetas' ? 2 : 1 }); await p.goto('file://' + A + '/graficos.html'); await p.evaluate(([a, d]) => { carga(a, d); return Promise.all([400, 500, 600].map(w => document.fonts.load(w + ' 30px Outfit')).concat(document.fonts.load('500 30px Plex'), document.fonts.load('400 30px Mano'), document.fonts.load('600 30px Mano2'))) }, [T, D]); return p };
  const lote = async (m, ks, alfa) => { const p = await abre(m), d = path.join(G, m); fs.mkdirSync(d, { recursive: true }); let ant = null, fa = null; for (const k of ks) { await p.evaluate(([m, t]) => pinta(m, t), [m, k / FPS]); const h = await p.evaluate(() => document.getElementById('r').innerHTML), f = path.join(d, c4(k) + (alfa ? '.png' : '.jpg')); if (!h) { fs.rmSync(f, { force: true }); ant = null; continue } if (h === ant) fs.copyFileSync(fa, f); else { if (h.includes('<img')) await p.evaluate(() => Promise.all([...document.images].map(i => i.decode()))); await p.screenshot(alfa ? { path: f, omitBackground: true } : { path: f, type: 'jpeg', quality: 94 }) } ant = h; fa = f } await p.close() };
  const parte = (m, ks, n, alfa) => Promise.all([...Array(n)].map((_, i) => lote(m, ks.slice(Math.floor(i * ks.length / n), Math.floor((i + 1) * ks.length / n)), alfa)));
  const rango = (a, b) => { const o = []; for (let k = Math.round(a * FPS); k < Math.round(b * FPS); k++) o.push(k); return o }, t0 = Date.now(), dice = m => console.log(m, ((Date.now() - t0) / 1000).toFixed(0) + ' s');
  if (iv >= 0) { const ks = v.slice(iv + 1).map(x => Math.round(+x * FPS)); await lote(modos[0] || 'capa', ks, ['capa', 'nota'].includes(modos[0] || 'capa')); await b.close(); return }
  if (todo || modos.includes('etiquetas')) { const p = await abre('etiquetas'); fs.mkdirSync(G + '/etiquetas', { recursive: true }); for (const e of ['experto', 'duda', 'h2', 'h1']) { await p.evaluate(e => pinta(e, 0), e); await (await p.$('#e')).screenshot({ path: `${G}/etiquetas/${e}.png`, omitBackground: true }) } dice('etiquetas') }
  if (todo || modos.includes('hojas')) { for (const m of ['pedido', 'factura']) await lote(m, rango(PL('1e')[0], PL('1e')[1]).slice(0, 1).concat(rango(...PL('2b')).slice(0, 1), rango(...PL('2c'))), false); dice('hojas') }
  if (todo || modos.includes('nota')) { await lote('nota', rango(...PL('6a')), true); dice('nota') }
  if (todo || modos.includes('movil')) { let ks = []; for (const n of ['1e', '2n', '4a', '4b', '4c', '4d', '4f', '5c']) ks = ks.concat(rango(...PL(n))); await parte('movil', ks, 2, false); dice('movil') }
  if (todo || modos.includes('capa')) { const r = ir >= 0 ? rango(+v[ir + 1], +v[ir + 2]) : rango(0, T.duracion); await parte('capa', r, 3, true); dice('capa') }
  await b.close();
})();
