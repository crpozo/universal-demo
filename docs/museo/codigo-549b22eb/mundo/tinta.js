// Motor de dibujo sin tarjeta gráfica: caras planas de atrás hacia adelante sobre un canvas 2D, con contorno de tinta.
// Cada color tiene cinco tonos según cómo le da la luz; de día y de noche cambia la tabla, no las caras.
const { sqrt, max, min, abs, floor } = Math, CERCA = .12, TONOS = 6;
const lee = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
export class Tinta {
  constructor(ctx) { this.c = ctx; this.colores = []; this.indice = new Map(); this.sol = [.62, .60, .50]; this.noche = 0; this.X = new Float32Array(4096); this.Y = new Float32Array(4096); this.Z = new Float32Array(4096); this.m = new Float64Array(12); this.tinta = '#1c2942'; this.brilla = new Set(); this.tabla = []; }
  /** Registra un color y devuelve su número. luz: brilla igual de día y de noche. */
  color(h, luz) { const k = h + (luz ? '*' : ''); if (!this.indice.has(k)) { this.indice.set(k, this.colores.length); if (luz) this.brilla.add(this.colores.length); this.colores.push(lee(h)); this.#tono(this.colores.length - 1); } return this.indice.get(k); }
  #tono(i) { // dos zonas: afuera (sol o luna) y adentro (luz cálida)
    const [r, g, b] = this.colores[i], n = this.noche, L = this.brilla.has(i), f = (a, q) => a + (q - a) * n, T = []; for (let z = 0; z < 2; z++) for (let t = 0; t < TONOS; t++) { const u = t / (TONOS - 1), k = L ? 1 : z ? .80 + .24 * u : .64 + .42 * u, frio = z ? 0 : 1 - u, q = L ? [1, 1, 1] : z ? [f(1.0, .98), f(.985, .86), f(.96, .70)] : [f(1 - .10 * frio, .30 + .06 * u), f(1 - .04 * frio, .38 + .07 * u), f(1 + .05 * frio, .60 + .10 * u)]; T.push(`rgb(${min(255, r * k * q[0]) | 0},${min(255, g * k * q[1]) | 0},${min(255, b * k * q[2]) | 0})`); } this.tabla[i] = T;
  }
  poneNoche(n) { this.noche = n; this.colores.forEach((_, i) => this.#tono(i)); const [a, b, c] = [28, 41, 66].map((v, i) => v + ([8, 12, 26][i] - v) * n); this.tinta = `rgb(${a | 0},${b | 0},${c | 0})`; }
  plano(i, u = 1, z = 0) { return this.tabla[i][z * TONOS + min(TONOS - 1, max(0, floor(u * TONOS)))]; }
  /** Toma la posición de una cámara de three.js y el tamaño del dibujo. */
  camara(cam, w, h) { const e = cam.matrixWorld.elements, m = this.m; this.w = w; this.h = h; this.f = h / 2 / Math.tan(cam.fov * Math.PI / 360); this.cx = w / 2; this.cy = h / 2; this.px = e[12]; this.py = e[13]; this.pz = e[14]; m[0] = e[0]; m[1] = e[1]; m[2] = e[2]; m[3] = e[4]; m[4] = e[5]; m[5] = e[6]; m[6] = -e[8]; m[7] = -e[9]; m[8] = -e[10]; this.lx = w / 2 / this.f; this.ly = h / 2 / this.f; }
  /** Distancia hacia adelante de un punto. */
  hondo(x, y, z) { const m = this.m; return m[6] * (x - this.px) + m[7] * (y - this.py) + m[8] * (z - this.pz); }
  punto(x, y, z) { const m = this.m; x -= this.px; y -= this.py; z -= this.pz; const q = m[6] * x + m[7] * y + m[8] * z; return q < CERCA ? null : [this.cx + this.f * (m[0] * x + m[1] * y + m[2] * z) / q, this.cy - this.f * (m[3] * x + m[4] * y + m[5] * z) / q, q]; }
  /** ¿Se ve una esfera? */
  ve(x, y, z, r) { const m = this.m; x -= this.px; y -= this.py; z -= this.pz; const q = m[6] * x + m[7] * y + m[8] * z; if (q < -r) return false; const a = abs(m[0] * x + m[1] * y + m[2] * z), b = abs(m[3] * x + m[4] * y + m[5] * z); return a < (q + r) * this.lx + r * 1.3 && b < (q + r) * this.ly + r * 1.3; }

  // ---- mallas: { P: puntos, F: [[i, j, k...]], C: color, T: tono, N: normales y plano, E: bordes, zona, centro }
  malla(P, F, C, { zona = 0, contorno = true, convexa = false, sombrea = true, plana = false } = {}) {
    P = Float32Array.from(P); const n = F.length, N = new Float32Array(n * 4), T = new Uint8Array(n), Q = new Float32Array(n * 3); let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < P.length; i++) { lo[i % 3] = min(lo[i % 3], P[i]); hi[i % 3] = max(hi[i % 3], P[i]); }
    F.forEach((f, i) => { let x = 0, y = 0, z = 0, a = 0, b = 0, c = 0; for (let k = 0; k < f.length; k++) { const p = f[k] * 3, q = f[(k + 1) % f.length] * 3; a += (P[p + 1] - P[q + 1]) * (P[p + 2] + P[q + 2]); b += (P[p + 2] - P[q + 2]) * (P[p] + P[q]); c += (P[p] - P[q]) * (P[p + 1] + P[q + 1]); x += P[p]; y += P[p + 1]; z += P[p + 2]; } const l = sqrt(a * a + b * b + c * c) || 1, m = f.length; a /= l; b /= l; c /= l; x /= m; y /= m; z /= m; N.set([a, b, c, a * x + b * y + c * z], i * 4); Q.set([x, y, z], i * 3); T[i] = sombrea ? this.tono(a, b, c) : TONOS - 2; });
    const o = { P, F, C: Uint16Array.from(C), T, N, Q, zona, convexa, plana, x: (lo[0] + hi[0]) / 2, y: (lo[1] + hi[1]) / 2, z: (lo[2] + hi[2]) / 2 }; o.r = sqrt((hi[0] - lo[0]) ** 2 + (hi[1] - lo[1]) ** 2 + (hi[2] - lo[2]) ** 2) / 2; if (contorno) o.E = this.bordes(P, F); return o;
  }
  tono(a, b, c) { const s = this.sol, d = (a * s[0] + b * s[1] + c * s[2]) / .94; return min(TONOS - 1, max(0, floor((.22 + .62 * max(0, d) + .16 * (b * .5 + .5)) * TONOS))); }
  bordes(P, F) { const id = new Map(), v = i => { const k = `${Math.round(P[i * 3] * 100)},${Math.round(P[i * 3 + 1] * 100)},${Math.round(P[i * 3 + 2] * 100)}`; if (!id.has(k)) id.set(k, i); return id.get(k); }, E = new Map(); F.forEach((f, n) => f.forEach((i, k) => { const a = v(i), b = v(f[(k + 1) % f.length]); if (a === b) return; const q = a < b ? a * 65536 + b : b * 65536 + a, e = E.get(q); if (e) e[3] = n; else E.set(q, [a, b, n, -1]); })); return Int32Array.from([...E.values()].flat()); }
  #ruta(f, n) { // una cara, recortada si pasa por detrás de la cámara
    const { c, X, Y, Z, cx, cy, f: F } = this; let corta = false; for (let k = 0; k < n; k++) if (Z[f[k]] < CERCA) { corta = true; break; }
    if (!corta) { for (let k = 0; k < n; k++) { const i = f[k], q = F / Z[i]; k ? c.lineTo(cx + X[i] * q, cy - Y[i] * q) : c.moveTo(cx + X[i] * q, cy - Y[i] * q); } c.closePath(); return; }
    let ya = false; const pon = (x, y, z) => { const q = F / z; ya ? c.lineTo(cx + x * q, cy - y * q) : c.moveTo(cx + x * q, cy - y * q); ya = true; }; for (let k = 0; k < n; k++) { const i = f[k], j = f[(k + 1) % n], a = Z[i], b = Z[j]; if (a >= CERCA) pon(X[i], Y[i], a); if (a >= CERCA !== b >= CERCA) { const t = (CERCA - a) / (b - a); pon(X[i] + (X[j] - X[i]) * t, Y[i] + (Y[j] - Y[i]) * t, CERCA); } } if (ya) c.closePath();
  }
  #lleva(P) { const { m, X, Y, Z, px, py, pz } = this, n = P.length / 3; for (let i = 0, k = 0; i < n; i++, k += 3) { const x = P[k] - px, y = P[k + 1] - py, z = P[k + 2] - pz; X[i] = m[0] * x + m[1] * y + m[2] * z; Y[i] = m[3] * x + m[4] * y + m[5] * z; Z[i] = m[6] * x + m[7] * y + m[8] * z; } }
  /** Dibuja una malla fija. */
  pinta(o, trazo = 1) { this.#lleva(o.P); const { F, N } = o, { px, py, pz } = this, v = this.vis ||= new Uint8Array(4096), L = this.L ||= []; L.length = 0; for (let i = 0, k = 0; i < F.length; i++, k += 4) { v[i] = N[k] * px + N[k + 1] * py + N[k + 2] * pz > N[k + 3] ? 1 : 0; if (v[i]) L.push(i); } if (L.length) this.#caras(o, L, v, o.T, trazo, this.hondo(o.x, o.y, o.z)); }
  #caras(o, L, v, T, trazo, d) {
    const { c, Z } = this, { F, C, E, zona, piel, plana } = o, z = zona * TONOS, D = this.D ||= new Float32Array(4096), K = this.K ||= new Uint16Array(4096); let varios = false; for (const i of L) { K[i] = C[i] * 8 + T[i]; if (K[i] !== K[L[0]]) varios = true; }
    if (plana) { if (varios) L.sort((a, b) => K[a] - K[b]); }                                                    // caras que no se tapan entre sí: juntas por color
    else if (!o.convexa && L.length > 1) { for (const i of L) { const f = F[i]; let s = 0; for (let k = 0; k < f.length; k++) s += Z[f[k]]; D[i] = piel ? floor(s / f.length * 28) : s / f.length; } L.sort((a, b) => D[b] - D[a] || K[a] - K[b]); }
    const g = trazo * min(4.5, max(.8, this.f * .017 / max(.5, d))); if (E && g > 0) { c.beginPath(); const { X, Y, cx, cy, f } = this; for (let i = 0; i < E.length; i += 4) { const a = v[E[i + 2]], b = E[i + 3] < 0 ? 0 : v[E[i + 3]]; if (a === b) continue; const p = E[i], q = E[i + 1]; if (Z[p] < CERCA || Z[q] < CERCA) continue; c.moveTo(cx + X[p] * f / Z[p], cy - Y[p] * f / Z[p]); c.lineTo(cx + X[q] * f / Z[q], cy - Y[q] * f / Z[q]); } const fino = g < 1.4; if (fino) { c.lineCap = 'butt'; c.lineJoin = 'bevel'; } c.lineWidth = g * 2; c.strokeStyle = this.tinta; c.stroke(); if (fino) c.lineCap = c.lineJoin = 'round'; }
    if (varios && piel) { const V = this.V ||= new Set(); V.clear(); for (const i of L) V.add(C[i]); c.lineWidth = 1; for (const k of V) { c.beginPath(); for (const i of L) if (C[i] === k) this.#ruta(F[i], F[i].length); c.fillStyle = c.strokeStyle = this.tabla[k][z + 3]; c.fill(); c.stroke(); } }   // base de cada prenda: tapa las rendijas entre caras
    else if (varios && L.length > 3 && !(d > 14)) { c.beginPath(); for (const i of L) this.#ruta(F[i], F[i].length); const m = L[L.length >> 1]; c.fillStyle = this.tabla[C[m]][z + T[m]]; c.fill(); }
    let ult = -1; for (let n = 0; n < L.length; n++) { const i = L[n]; if (K[i] !== ult) { if (ult >= 0) c.fill(); c.beginPath(); c.fillStyle = this.tabla[C[i]][z + T[i]]; ult = K[i]; } this.#ruta(F[i], F[i].length); } if (ult >= 0) c.fill();
  }
  /** Estampa de una malla vista de frente desde (dx, dy, dz) metros: se dibuja una vez y sirve para lo lejano. */
  sello(o, alto, ancho, y0, px, dx, dy, dz, pinta) {
    const c = document.createElement('canvas'), m = 1.12; c.height = Math.round(px); c.width = Math.round(px * ancho / alto); const t = new Tinta(c.getContext('2d')); for (const k of ['colores', 'indice', 'brilla', 'tabla', 'noche', 'tinta', 'sol', 'X', 'Y', 'Z']) t[k] = this[k]; t.c.lineCap = t.c.lineJoin = 'round'; const l = Math.hypot(dx, dz) || 1, a = dx / l, b = dz / l, q = Math.hypot(dx, dy, dz), cy = y0 + alto / 2, C = [o.x + dx, cy + dy, o.z + dz], f = [-dx / q, -dy / q, -dz / q], r = [b, 0, -a], u = [f[2] * r[1] - f[1] * r[2], f[0] * r[2] - f[2] * r[0], f[1] * r[0] - f[0] * r[1]].map(v => v);
    if (u[1] < 0) for (let i = 0; i < 3; i++) u[i] = -u[i]; t.m = Float64Array.from([...r, ...u, ...f]); [t.px, t.py, t.pz] = C; t.w = c.width; t.h = c.height; t.cx = c.width / 2; t.cy = c.height / 2; t.f = c.height / alto / m * q; t.lx = t.ly = 9; pinta ? pinta(t) : t.pinta(o, px > 130 ? 1.1 : 1.6); c.m = m; return c;
  }
  /** Dibuja una malla que se mueve: M es la matriz de three.js; P puede ser otra pose de los mismos puntos. */
  pintaEn(o, M, P = o.P, trazo = 1) {
    const e = M.elements, m = this.m, { X, Y, Z, px, py, pz } = this, n = P.length / 3; for (let i = 0, k = 0; i < n; i++, k += 3) { const a = P[k], b = P[k + 1], c = P[k + 2], x = e[0] * a + e[4] * b + e[8] * c + e[12] - px, y = e[1] * a + e[5] * b + e[9] * c + e[13] - py, z = e[2] * a + e[6] * b + e[10] * c + e[14] - pz; X[i] = m[0] * x + m[1] * y + m[2] * z; Y[i] = m[3] * x + m[4] * y + m[5] * z; Z[i] = m[6] * x + m[7] * y + m[8] * z; if (Z[i] < CERCA) return; }
    const { F, N } = o, v = this.vis ||= new Uint8Array(4096), T = this.Tm ||= new Uint8Array(4096), L = this.L ||= []; L.length = 0; const s = this.sol, l = sqrt(e[0] * e[0] + e[1] * e[1] + e[2] * e[2]) || 1, sx = (e[0] * s[0] + e[1] * s[1] + e[2] * s[2]) / l, sy = (e[4] * s[0] + e[5] * s[1] + e[6] * s[2]) / l, sz = (e[8] * s[0] + e[9] * s[1] + e[10] * s[2]) / l;
    for (let i = 0; i < F.length; i++) { const f = F[i], a = f[0], b = f[1], c = f[2], ax = X[a] / Z[a], ay = Y[a] / Z[a], bx = X[b] / Z[b] - ax, by = Y[b] / Z[b] - ay, q = bx * (Y[c] / Z[c] - ay) - by * (X[c] / Z[c] - ax); v[i] = q > 0 ? 1 : 0; if (v[i]) { L.push(i); const k = i * 4, d = (N[k] * sx + N[k + 1] * sy + N[k + 2] * sz) / .94; T[i] = min(TONOS - 1, max(0, floor((.22 + .62 * max(0, d) + .16 * (N[k + 1] * .5 + .5)) * TONOS))); } }
    if (L.length) this.#caras(o, L, v, T, trazo, this.hondo(e[12], e[13], e[14]));
  }

  // ---- piezas sueltas
  /** Polígono en el suelo (o a otra altura): puntos [x, z, x, z, ...]. */
  suelo(S, color, y = 0, alfa = 1) {
    const { c, m, px, py, pz, cx, cy, f } = this, n = S.length / 2; let ya = false, ax, ay, az, x0, y0, z0; c.beginPath(); const pon = (x, h, z) => { const q = f / z; ya ? c.lineTo(cx + x * q, cy - h * q) : c.moveTo(cx + x * q, cy - h * q); ya = true; }, yy = y - py;
    for (let i = 0; i <= n; i++) { const k = (i % n) * 2, x = S[k] - px, z = S[k + 1] - pz, X = m[0] * x + m[1] * yy + m[2] * z, Y = m[3] * x + m[4] * yy + m[5] * z, Z = m[6] * x + m[7] * yy + m[8] * z; if (i) { if ((az >= CERCA) !== (Z >= CERCA)) { const t = (CERCA - az) / (Z - az); pon(ax + (X - ax) * t, ay + (Y - ay) * t, CERCA); } if (Z >= CERCA && i < n) pon(X, Y, Z); } else if (Z >= CERCA) pon(X, Y, Z); ax = X; ay = Y; az = Z; }
    if (!ya) return; c.closePath(); if (alfa < 1) c.globalAlpha = alfa; c.fillStyle = color; c.fill(); if (alfa < 1) c.globalAlpha = 1;
  }
  elipse(x, z, a, b, color, alfa = 1, y = 0, giro = 0, n = 18) { const S = [], s = Math.sin(giro), k = Math.cos(giro); for (let i = 0; i < n; i++) { const t = i / n * 6.2832, u = Math.cos(t) * a, v = Math.sin(t) * b; S.push(x + u * k + v * s, z - u * s + v * k); } this.suelo(S, color, y, alfa); }
  /** Línea por puntos del espacio; el grosor va en metros. */
  linea(P, ancho, color, alfa = 1, cierra = false) { const c = this.c; let ya = false, q = 0; c.beginPath(); for (const p of P) { const a = this.punto(...p); if (!a) { ya = false; continue; } ya ? c.lineTo(a[0], a[1]) : c.moveTo(a[0], a[1]); ya = true; q = a[2]; } if (!q) return; if (cierra) c.closePath(); c.globalAlpha = alfa; c.lineWidth = max(.7, ancho * this.f / q); c.strokeStyle = color; c.stroke(); c.globalAlpha = 1; }
  cara(P, color, alfa = 1, borde = 0) { const c = this.c, A = P.map(p => this.punto(...p)); if (A.includes(null)) return; c.beginPath(); A.forEach((a, i) => i ? c.lineTo(a[0], a[1]) : c.moveTo(a[0], a[1])); c.closePath(); if (borde) { c.lineWidth = max(1, borde * this.f / A[0][2]) * 2; c.strokeStyle = this.tinta; c.stroke(); } c.globalAlpha = alfa; c.fillStyle = color; c.fill(); c.globalAlpha = 1; }
  bola(x, y, z, r, color, borde = 0, alfa = 1) { const p = this.punto(x, y, z); if (!p) return; const c = this.c, q = r * this.f / p[2]; c.beginPath(); c.arc(p[0], p[1], max(.6, q), 0, 6.2832); if (borde) { c.lineWidth = max(1, borde * this.f / p[2]) * 2; c.strokeStyle = this.tinta; c.stroke(); } c.globalAlpha = alfa; c.fillStyle = color; c.fill(); c.globalAlpha = 1; }
  /** Estampa plana que siempre mira a la cámara, apoyada en el suelo. */
  estampa(im, x, y, z, alto) { const p = this.punto(x, y, z); if (!p) return; const h = alto * this.f / p[2], w = h * im.width / im.height; if (h < 2) return; this.c.drawImage(im, p[0] - w / 2, p[1] - h, w, h); }
  /** Estampa hecha con sello(): va centrada en la altura de la malla. */
  pegado(im, x, y, z, alto) { const p = this.punto(x, y, z); if (!p) return; const h = alto * im.m * this.f / p[2], w = h * im.width / im.height; if (h >= 2) this.c.drawImage(im, p[0] - w / 2, p[1] - h / 2, w, h); }
  /** Imagen en perspectiva: esquinas arriba-izq., arriba-der., abajo-der., abajo-izq. Se dibuja en franjas verticales. */
  imagen(im, w, h, Q) {
    const A = Q.map(p => this.punto(...p)); if (A.includes(null)) return; const c = this.c, [a, b, d, e] = A, ancho = b[0] - a[0]; if (ancho < 1) return; const n = max(1, min(160, Math.ceil(min(ancho / 2, (abs(b[1] - a[1]) + abs(d[1] - e[1])) / 1.6)))); c.save(); let u0 = 0, x0 = a[0];   // la cámara nunca se ladea: cada franja vertical queda vertical y encaja exacta
    for (let i = 1; i <= n; i++) { const t = i / n, m = (i - .5) / n, x = a[0] + ancho * t, u = t / b[2] / ((1 - t) / a[2] + t / b[2]), y = a[1] + (b[1] - a[1]) * m, s = e[1] + (d[1] - e[1]) * m, xa = e[0] + (d[0] - e[0]) * (i - 1) / n, su = (u - u0) * w; if (su > .01) { c.setTransform((x - x0) / su, 0, (xa - x0) / h, (s - y) / h, x0, y); const q = min(w - u0 * w, su + (n > 1 ? .6 * su / (x - x0) : 0)); c.drawImage(im, u0 * w, 0, q, h, 0, 0, q, h); } u0 = u; x0 = x; } c.restore();
  }
  /** Texto pintado en una pared: centro, dirección a la derecha y alto de letra en metros. */
  texto(t, x, y, z, dx, dz, alto, color, peso = 600) { const p = this.punto(x, y, z), r = this.punto(x + dx, y, z + dz), u = this.punto(x, y + 1, z); if (!p || !r || !u || p[2] < 2.4 || r[0] - p[0] < 1.5 || abs(p[0] - this.cx) > this.w * .62 || abs(r[1] - p[1]) > (r[0] - p[0]) * 1.1) return; const c = this.c, k = alto / 100; c.save(); c.setTransform((r[0] - p[0]) * k, (r[1] - p[1]) * k, (p[0] - u[0]) * k, (p[1] - u[1]) * k, p[0], p[1]); c.font = `${peso} 100px Outfit, sans-serif`; c.textAlign = 'center'; c.fillStyle = color; c.fillText(t, 0, 0); c.restore(); }
}
/** Bola de pocas caras, con los puntos algo movidos para que parezca hecha a mano. */
export function bola(x, y, z, rx, ry = rx, rz = rx, sem = 1, tosca = .12) {
  const t = 1.618, V = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]], F = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]], l = sqrt(1 + t * t), g = sem * 2.4, s = Math.sin(g), c = Math.cos(g);
  const P = V.flatMap((v, i) => { const q = (1 + tosca * Math.sin(i * 12.9 + sem * 7.7)) / l, a = v[0] * c - v[2] * s, b = v[0] * s + v[2] * c; return [x + a * q * rx, y + v[1] * q * ry, z + b * q * rz]; }); return { P, F };
}
/** Junta partes { P, F, c } en una sola malla. */
export function junta(partes) { const P = [], F = [], C = []; for (const q of partes) { const n = P.length / 3; P.push(...q.P); q.F.forEach((f, i) => { F.push(f.map(k => k + n)); C.push(Array.isArray(q.c) ? q.c[i % q.c.length] : q.c); }); } return [P, F, C]; }
/** Prisma o cono de n lados entre dos alturas; r1 = 0 termina en punta. */
export function tronco(x, y0, z, r0, y1, r1, n = 6, dx = 0, dz = 0, tapa = true) { const P = [], F = []; for (const [y, r, a, b] of [[y0, r0, 0, 0], [y1, r1, dx, dz]]) for (let i = 0; i < n; i++) { const t = i / n * 6.2832; P.push(x + a + Math.cos(t) * r, y, z + b - Math.sin(t) * r); } for (let i = 0; i < n; i++) { const j = (i + 1) % n; F.push(r1 ? [i, j, n + j, n + i] : [i, j, n + i]); } if (tapa && r1) F.push(Array.from({ length: n }, (_, i) => n + i)); return { P, F }; }
export function caja(x, y, z, a, b, c, giro = 0) { const s = Math.sin(giro), k = Math.cos(giro), P = []; for (const v of [-1, 1]) for (const [u, w] of [[-1, 1], [1, 1], [1, -1], [-1, -1]]) { const X = u * a / 2, Z = w * c / 2; P.push(x + X * k + Z * s, y + v * b / 2, z - X * s + Z * k); } return { P, F: [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7], [3, 2, 1, 0]] }; }
