// Minimapa redondo: norte arriba, centrado en la guía. Los puntos son las estaciones; los visitados quedan en teal.
const PX = 7;                                                          // píxeles por metro del dibujo base
export class Minimapa {
  constructor(lienzo, mundo) {
    this.c = lienzo; this.g = lienzo.getContext('2d'); this.d = mundo.d; const L = this.L = mundo.d.lado, n = L * 2 * PX, b = this.base = document.createElement('canvas'); b.width = b.height = n; const g = b.getContext('2d'), im = g.createImageData(n, n), D = im.data;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = i / PX - L, z = j / PX - L, a = ((Math.atan2(z, x) / (Math.PI * 2)) % 1 + 1) % 1 * mundo.d.orilla.length, o = mundo.d.orilla, k = a | 0, R = o[k % o.length] * (1 - a + k) + o[(k + 1) % o.length] * (a - k), q = (j * n + i) * 4; if (Math.hypot(x, z) > R) continue; const p = mundo.aPasto(x, z), [r, v, w] = p < 0 ? [250, 248, 243] : p < .35 ? [214, 218, 214] : [176, 205, 176]; D[q] = r; D[q + 1] = v; D[q + 2] = w; D[q + 3] = 255; }
    g.putImageData(im, 0, 0); const X = x => (x + L) * PX; g.fillStyle = '#8fc6d6'; for (const e of [-1, 1]) { g.beginPath(); g.ellipse(X(e * 11.7), X(15), 4.05 * PX, 2.3 * PX, 0, 0, 7); g.fill(); }
    g.strokeStyle = '#24344E'; g.lineWidth = 4; g.beginPath(); mundo.d.muros.forEach(([x, z], i) => i ? g.lineTo(X(x), X(z)) : g.moveTo(X(x), X(z))); g.stroke(); g.fillStyle = '#e8a5b8'; g.beginPath(); g.arc(X(mundo.d.centro[0]), X(mundo.d.centro[1]), 2.7 * PX, 0, 7); g.fill();
    g.strokeStyle = '#14161A'; g.lineWidth = 5; for (const e of mundo.d.estaciones) { g.beginPath(); g.moveTo(X(e.pantalla[0] - e.t[0] * 2.8), X(e.pantalla[1] - e.t[1] * 2.8)); g.lineTo(X(e.pantalla[0] + e.t[0] * 2.8), X(e.pantalla[1] + e.t[1] * 2.8)); g.stroke(); }
  }
  pinta(p, giro, activa, vistas, ruta) {
    const { c, g } = this, r = Math.min(2, devicePixelRatio || 1), w = c.clientWidth; if (!w) return; if (c.width !== Math.round(w * r)) c.width = c.height = Math.round(w * r); const n = c.width, e = n / 40, s = e / PX, X = x => (x - p.x) * e + n / 2, Z = z => (z - p.z) * e + n / 2;
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#dfe8f5'; g.fillRect(0, 0, n, n); g.drawImage(this.base, X(-this.L), Z(-this.L), this.base.width * s, this.base.height * s);
    if (ruta) { g.strokeStyle = '#50978D'; g.lineWidth = 2.5 * r; g.setLineDash([5 * r, 5 * r]); g.beginPath(); g.moveTo(n / 2, n / 2); for (const q of ruta) g.lineTo(X(q[0]), Z(q[1])); g.stroke(); g.setLineDash([]); }
    g.textAlign = 'center'; g.textBaseline = 'middle'; g.font = `600 ${10.5 * r}px Outfit, sans-serif`;
    const pto = (x, z, t, on, ya) => { let a = X(x), b = Z(z); const d = Math.hypot(a - n / 2, b - n / 2), R = n / 2 - 13 * r; if (d > R) { a = n / 2 + (a - n / 2) * R / d; b = n / 2 + (b - n / 2) * R / d; } g.beginPath(); g.arc(a, b, (on ? 10.5 : 8.5) * r, 0, 7); g.fillStyle = on ? '#0e0d12' : ya ? '#377268' : '#fff'; g.fill(); g.lineWidth = 1.5 * r; g.strokeStyle = on ? '#69c7b9' : '#377268'; g.stroke(); g.fillStyle = on || ya ? '#fff' : '#24344E'; g.fillText(t, a, b + .5 * r); };
    this.d.estaciones.forEach((q, k) => pto(q.podio[0], q.podio[1], k + 1, k === activa, vistas.has(k))); pto(...this.d.portico, '?', activa === 6, false);
    g.save(); g.translate(n / 2, n / 2); g.rotate(Math.PI - giro); g.beginPath(); g.moveTo(0, -9 * r); g.lineTo(6.5 * r, 7 * r); g.lineTo(0, 3.5 * r); g.lineTo(-6.5 * r, 7 * r); g.closePath(); g.fillStyle = '#50978D'; g.fill(); g.lineWidth = 2 * r; g.strokeStyle = '#fff'; g.stroke(); g.restore();
  }
}
