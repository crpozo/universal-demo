// Dibuja las pantallas cuadro a cuadro: node sacar.cjs   deja renders/promo/ui/<nombre>/000.jpg...
const { chromium } = require('/opt/node22/lib/node_modules/playwright'), fs = require('fs'), path = require('path');
const D = path.join(__dirname, '../../cinematics/renders/promo/ui'), S = { facturas: 3.6, banco: 1.6, correo: 4.6, cotiza: 3.2 };
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1600, height: 920 } }); await p.goto('file://' + path.join(__dirname, 'pantallas.html')); await p.evaluate(() => Promise.all([400, 500, 600].map(w => document.fonts.load(w + ' 30px Outfit'))));
  for (const [n, s] of Object.entries(S)) { const d = path.join(D, n); fs.mkdirSync(d, { recursive: true }); let ant = null; for (let i = 0; i < s * 24; i++) { await p.evaluate(([n, t]) => pinta(n, t), [n, i / 24]); const h = await p.evaluate(() => document.getElementById('r').innerHTML), f = path.join(d, String(i).padStart(3, '0') + '.jpg'); if (h === ant) fs.copyFileSync(path.join(d, String(i - 1).padStart(3, '0') + '.jpg'), f); else await p.screenshot({ path: f, type: 'jpeg', quality: 93 }); ant = h; } console.log(n, Math.ceil(s * 24)); }
  await b.close();
})();
