// La guía sobre la patineta: física, choques, piloto automático, estela y cámara que la sigue.
import * as THREE from 'three';
import { cargador, conSonda, nuevaSonda, suave, mezcla } from './mundo.js';

const { PI, sin, cos, min, max, abs, hypot, atan2, exp } = Math, TAU = PI * 2, V = (...a) => new THREE.Vector3(...a);
const ang = d => ((d + PI) % TAU + TAU) % TAU - PI;                    // diferencia de ángulo en -π..π
const RADIO = .5, PASEO = 5.4, TURBO = 10.5, ALTO = .27;

/** Carga el modelo y prepara sus materiales. Se puede clonar para la portada. */
export async function cargaGuia() { const g = await cargador.loadAsync(new URL('./guia.glb', import.meta.url).href); return g; }
export class Cuerpo {
  constructor(gltf, clona, sonda = nuevaSonda()) {
    this.sonda = sonda; const o = this.modelo = clona(gltf.scene), ya = new Map(); this.raiz = new THREE.Group(); this.inclina = new THREE.Group(); this.raiz.add(this.inclina); this.inclina.add(o);
    o.traverse(m => { if (!m.isMesh) return; m.frustumCulled = false; const v = m.material; if (!ya.has(v)) { const n = conSonda(v.clone(), sonda); if (/luz/i.test(v.name)) { n.emissive.set(0x1fe8cc); n.emissiveIntensity = 2.4; n.toneMapped = false; this.luz = n; } if (/goma/i.test(v.name)) n.roughness = .8; if (/hair/i.test(v.name)) { n.alphaTest = .42; n.transparent = false; n.side = THREE.DoubleSide; } if (n.map) n.map.anisotropy = 4; ya.set(v, n); } m.material = ya.get(v); });
    this.mx = new THREE.AnimationMixer(o); this.a = {}; for (const c of gltf.animations) { const x = this.a[c.name] = this.mx.clipAction(c); x.play(); x.setEffectiveWeight(c.name === 'Flota' ? 1 : 0); } this.w = { v: 0, l: 0 }; this.mx.update(0);
  }
  /** vel 0..1 (turbo), lado -1..1 (izquierda, derecha) */
  avanzar(dt, vel, lado) {
    const w = this.w, k = min(1, dt * 6); w.v += (vel - w.v) * k; w.l += (lado - w.l) * k; const l = min(1, abs(w.l)), v = w.v * (1 - l * .6), f = max(0, 1 - l - v); this.a.Flota?.setEffectiveWeight(f); this.a.Rapido?.setEffectiveWeight(v); this.a.Izquierda?.setEffectiveWeight(w.l < 0 ? l : 0); this.a.Derecha?.setEffectiveWeight(w.l > 0 ? l : 0); this.mx.update(dt);
  }
}

export class Guia {
  constructor(mundo, cuerpo) {
    this.m = mundo; this.c = cuerpo; this.c.raiz.visible = false; mundo.escena.add(this.c.raiz); this.p = V(0, 0, 0); this.v = V(); this.giro = PI; this.mov = { x: 0, z: 0, turbo: false }; this.lado = 0; this.h = 0; this.ruta = null;
    this.cam = { yaw: 0, pitch: .12, dist: 5.2, libre: 0, p: V(), t: V(), foco: 0, k: -1, quieta: 0, vuelo: null, listo: false }; this.#red(); this.#estela();
  }
  // ---- terreno
  #red() {
    const d = this.m.d; this.cir = d.circulos; this.tra = d.tramos.map(t => [...t]); for (let i = 1; i < d.muros.length; i++) this.tra.push([...d.muros[i - 1], ...d.muros[i], .30]); this.muros = this.tra.filter(t => t[4] >= .29);
    // rejilla de 1 m para el piloto automático: 1 pavimento, 2 césped (cuesta el doble), 0 bloqueado
    const L = this.L = 38, n = this.n = 76; this.libre = new Uint8Array(n * n); for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = i - L + .5, z = j - L + .5; let ok = this.#orilla(x, z) < -2.4; if (ok) for (const [a, b, r] of this.cir) if (hypot(x - a, z - b) < r + .85) { ok = false; break; } if (ok) for (const t of this.tra) if (this.#aTramo(x, z, t) < t[4] + .85) { ok = false; break; } this.libre[j * n + i] = ok ? (this.m.aPasto(x, z) < -.45 ? 1 : 2) : 0; }
  }
  #orilla(x, z) { const o = this.m.d.orilla, a = ((atan2(z, x) / TAU) % 1 + 1) % 1 * o.length, i = a | 0, f = a - i; return hypot(x, z) - (o[i % o.length] * (1 - f) + o[(i + 1) % o.length] * f); }
  #aTramo(x, z, t) { const dx = t[2] - t[0], dz = t[3] - t[1], q = max(0, min(1, ((x - t[0]) * dx + (z - t[1]) * dz) / (dx * dx + dz * dz || 1))); this.cx = t[0] + dx * q; this.cz = t[1] + dz * q; return hypot(x - this.cx, z - this.cz); }
  #choca() {
    const p = this.p, v = this.v; const saca = (nx, nz, d) => { p.x += nx * d; p.z += nz * d; const k = v.x * nx + v.z * nz; if (k < 0) { v.x -= nx * k * 1.15; v.z -= nz * k * 1.15; } };
    for (let r = 0; r < 2; r++) { for (const [a, b, q] of this.cir) { const dx = p.x - a, dz = p.z - b, d = hypot(dx, dz), f = q + RADIO - d; if (f > 0) saca(dx / (d || 1), dz / (d || 1), f); } for (const t of this.tra) { const d = this.#aTramo(p.x, p.z, t), f = t[4] + RADIO - d; if (f > 0) saca((p.x - this.cx) / (d || 1), (p.z - this.cz) / (d || 1), f); } }
    const e = this.#orilla(p.x, p.z) + 2.0; if (e > 0) { const d = hypot(p.x, p.z); saca(-p.x / d, -p.z / d, e); }
  }

  // ---- piloto automático: A* sobre la rejilla y luego se recortan esquinas
  #ve(a, b) { const cel = p => this.libre[((p[1] + this.L) | 0) * this.n + ((p[0] + this.L) | 0)], tope = cel(a) === 1 && cel(b) === 1 ? 1 : 2; const d = hypot(b[0] - a[0], b[1] - a[1]), k = Math.ceil(d / .4); for (let i = 1; i < k; i++) { const x = a[0] + (b[0] - a[0]) * i / k, z = a[1] + (b[1] - a[1]) * i / k; const c = cel([x, z]); if (!c || c > tope) return false; } return true; }
  #cerca(x, z) { const n = this.n, L = this.L; let m = 1e9, r = 0; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) if (this.libre[j * n + i]) { const d = hypot(i - L + .5 - x, j - L + .5 - z); if (d < m) { m = d; r = j * n + i; } } return r; }
  camino(x, z) {
    const n = this.n, L = this.L, a = this.#cerca(this.p.x, this.p.z), b = this.#cerca(x, z), g = new Float32Array(n * n).fill(1e9), de = new Int32Array(n * n).fill(-1), bx = b % n, bz = (b / n) | 0, ab = [[0, a]]; g[a] = 0; const xy = i => [i % n - L + .5, ((i / n) | 0) - L + .5];
    while (ab.length) { let mi = 0; for (let i = 1; i < ab.length; i++) if (ab[i][0] < ab[mi][0]) mi = i; const [, i] = ab.splice(mi, 1)[0]; if (i === b) break; const cx = i % n, cz = (i / n) | 0; for (let dz = -1; dz < 2; dz++) for (let dx = -1; dx < 2; dx++) { const X = cx + dx, Z = cz + dz, j = Z * n + X; if ((!dx && !dz) || X < 0 || Z < 0 || X >= n || Z >= n || !this.libre[j]) continue; const q = g[i] + hypot(dx, dz) * this.libre[j]; if (q < g[j] - 1e-4) { g[j] = q; de[j] = i; ab.push([q + hypot(X - bx, Z - bz), j]); } } }
    if (de[b] < 0 && a !== b) return [[x, z]]; const P = []; for (let i = b; i >= 0; i = de[i]) P.unshift(xy(i)); P[P.length - 1] = [x, z]; const R = [[this.p.x, this.p.z]]; let i = 0; while (i < P.length - 1) { let j = P.length - 1; while (j > i + 1 && !this.#ve(R[R.length - 1], P[j])) j--; R.push(P[j]); i = j; } return R.slice(1);
  }
  /** Va sola hasta (x, z) y al llegar mira hacia giro. */
  ve(x, z, giro, alLlegar) { this.ruta = { P: this.camino(x, z), giro, alLlegar, t: 0 }; this.cam.libre = 0; }
  suelta() { const r = this.ruta; this.ruta = null; return !!r; }
  coloca(x, z, giro) { this.p.set(x, 0, z); this.v.set(0, 0, 0); this.giro = giro; this.ruta = null; this.cam.yaw = giro; this.cam.listo = false; this.cam.foco = 0; this.#punto(true); }

  // ---- movimiento
  avanzar(dt, calma = false) {
    this.h += dt; let dx = 0, dz = 0, vm = this.mov.turbo ? TURBO : PASEO, fin = null; const mv = hypot(this.mov.x, this.mov.z);
    if (this.ruta) {
      const R = this.ruta; R.t += dt; let [x, z] = R.P[0], d = hypot(x - this.p.x, z - this.p.z); while (R.P.length > 1 && d < 1.5) { R.P.shift(); [x, z] = R.P[0]; d = hypot(x - this.p.x, z - this.p.z); }
      let resto = d; for (let i = 1; i < R.P.length; i++) resto += hypot(R.P[i][0] - R.P[i - 1][0], R.P[i][1] - R.P[i - 1][1]); if ((R.P.length === 1 && d < .32) || R.t > 30) { fin = R; this.ruta = null; vm = 0; } else { dx = (x - this.p.x) / d; dz = (z - this.p.z) / d; vm = min(8.2, .5 + resto * 1.5); }
    } else if (mv > .08) { const s = sin(this.cam.yaw), c = cos(this.cam.yaw), q = min(1, mv); dx = (s * this.mov.z - c * this.mov.x) / mv; dz = (c * this.mov.z + s * this.mov.x) / mv; vm *= q; } else vm = 0;
    const pasto = this.m.aPasto(this.p.x, this.p.z) > .1; if (pasto) vm *= .72; const k = 1 - exp(-dt * (vm ? (this.ruta ? 3.6 : 2.7) : 2.1)); this.v.x += (dx * vm - this.v.x) * k; this.v.z += (dz * vm - this.v.z) * k; this.p.x += this.v.x * dt; this.p.z += this.v.z * dt; this.#choca();
    const vel = this.vel = hypot(this.v.x, this.v.z), meta = vm > .2 && vel > .25 ? atan2(this.v.x, this.v.z) : this.fin ?? this.giro, d = ang(meta - this.giro), w = d * (1 - exp(-dt * (vel > .5 ? 7 : 3.2))); this.giro += w; if (fin && fin.giro !== undefined) { this.fin = fin.giro; this.cam.encara = fin.giro; } if (vm > .2) this.fin = undefined; else if (this.fin !== undefined && abs(ang(this.fin - this.giro)) < .01) this.fin = undefined;
    const l = max(-1, min(1, -(w / max(dt, 1e-3)) * vel * .062)); this.lado += (l - this.lado) * min(1, dt * 7); this.c.avanzar(calma ? 0 : dt, suave(PASEO + .6, TURBO - .6, vel), this.lado); this.#punto(calma); this.#rastro(dt); if (fin) fin.alLlegar?.();
  }
  #punto(quieto) {
    const p = this.p, y = max(0, this.m.altura(p.x, p.z)), r = this.c.raiz; this.y = this.y === undefined ? y : this.y + (y - this.y) * .15; r.position.set(p.x, ALTO + this.y + (quieto ? 0 : sin(this.h * 1.55) * .035), p.z); r.rotation.y = this.giro - PI / 2; this.c.inclina.rotation.x = this.lado * .26; this.c.inclina.rotation.z = quieto ? 0 : .018 * sin(this.h * 1.2) + min(.09, (this.vel || 0) * .006);
    this.m.sondea(p.x, p.z, this.c.sonda, .14); this.m.guia(p.x, p.z, this.giro, r.visible ? 1 : 0); if (this.c.luz) this.c.luz.emissiveIntensity = 2 + (this.vel || 0) * .12;
  }

  // ---- estela
  #estela() {
    const n = this.nE = 42, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3)); g.setAttribute('q', new THREE.BufferAttribute(new Float32Array(n * 2), 1)); const x = []; for (let i = 0; i < n - 1; i++) x.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); g.setIndex(x);
    this.estela = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, toneMapped: false, uniforms: { f: { value: 0 } }, vertexShader: 'attribute float q; varying float vQ; void main(){ vQ = q; gl_Position = projectionMatrix * viewMatrix * vec4(position, 1.); }', fragmentShader: 'varying float vQ; uniform float f; void main(){ float a = pow(1. - vQ, 1.7) * f; gl_FragColor = vec4(mix(vec3(.12, .92, .80), vec3(.42, .36, 1.), vQ) , a * .62); \n#include <colorspace_fragment>\n}' })); this.estela.frustumCulled = false; this.m.escena.add(this.estela); this.tr = []; this.tE = 0;
  }
  #rastro(dt) {
    this.tE += dt; const s = sin(this.giro), c = cos(this.giro), x = this.p.x - s * .62, z = this.p.z - c * .62, y = this.c.raiz.position.y - .07; if (this.tE > .022 || !this.tr.length) { this.tE = 0; this.tr.unshift([x, y, z, c * .13, -s * .13]); if (this.tr.length > this.nE) this.tr.pop(); } else this.tr[0] = [x, y, z, c * .13, -s * .13];
    const P = this.estela.geometry.attributes.position, Q = this.estela.geometry.attributes.q; for (let i = 0; i < this.nE; i++) { const t = this.tr[min(i, this.tr.length - 1)], w = 1 - i / this.nE * .5; P.setXYZ(i * 2, t[0] + t[3] * w, t[1], t[2] + t[4] * w); P.setXYZ(i * 2 + 1, t[0] - t[3] * w, t[1], t[2] - t[4] * w); Q.setX(i * 2, i / (this.nE - 1)); Q.setX(i * 2 + 1, i / (this.nE - 1)); } P.needsUpdate = Q.needsUpdate = true; this.estela.material.uniforms.f.value += (suave(1.2, 7, this.vel) - this.estela.material.uniforms.f.value) * min(1, dt * 5);
  }

  // ---- cámara
  arrastra(dx, dy) { const c = this.cam; c.yaw -= dx; c.pitch = max(-.06, min(.62, c.pitch + dy)); c.libre = 2.2; c.quieta = 0; }
  /** k: estación en la que está (o -1). cerca 0..1: acercarse a su pantalla para abrir la ficha. */
  camara(dt, k, cerca, calma) {
    const c = this.cam, a = this.m.camara, alto = this.m.h > this.m.w, vel = this.vel || 0, d = this.m.d; const fov = alto ? 66 : this.m.w / this.m.h < 1.5 ? 58 : 52;
    c.libre = max(0, c.libre - dt); c.quieta = vel < .6 && !this.ruta && hypot(this.mov.x, this.mov.z) < .08 && !c.libre ? c.quieta + dt : 0; if (!c.libre && vel > .5) { const q = ang(this.giro - c.yaw); c.yaw += q * (1 - exp(-dt * (this.ruta ? 2.3 : 1.25) * min(1, vel / 4) * (abs(q) > 2.4 ? .25 : 1))); c.pitch += (.115 - c.pitch) * (1 - exp(-dt * 1.2)); }
    if (hypot(this.mov.x, this.mov.z) > .08 || c.libre) c.encara = undefined; if (c.encara !== undefined && k < 0 && !this.ruta) c.yaw += ang(c.encara - c.yaw) * (1 - exp(-dt * 2.4));   // al llegar, la vista queda detrás de la guía
    const foco = k >= 0 && c.quieta > .35 || cerca > .001 ? 1 : 0; if (foco && k >= 0) c.k = k; if (foco && k >= 0) { const e = d.estaciones[k]; c.yaw += ang(atan2(-e.n[0], -e.n[1]) - c.yaw) * (1 - exp(-dt * 2)); } c.foco += (foco - c.foco) * (1 - exp(-dt * (foco ? 1.9 : 3.4))); if (calma) c.foco = foco;
    const T = this.tT ||= V(), P = this.tP ||= V(), dist = (alto ? 5.0 : 5.4) + vel * .13, s = sin(c.yaw), q = cos(c.yaw), cp = cos(c.pitch), y = this.c.raiz.position.y; T.set(this.p.x + s * .7, y + 1.12, this.p.z + q * .7); let L = dist; const ox = this.p.x, oz = this.p.z; // la cámara no atraviesa muros
    for (let i = 1; i <= 14; i++) { const l = dist * i / 14, x = ox - s * cp * l, z = oz - q * cp * l; let t = false; for (const m of this.muros) if (this.#aTramo(x, z, m) < m[4] + .25) { t = true; break; } if (t) { L = max(1.4, l - .45); break; } } c.largo = c.largo === undefined ? L : c.largo + (L - c.largo) * (1 - exp(-dt * (L < c.largo ? 12 : 2.5)));
    P.set(ox - s * cp * c.largo, y + 1.28 + sin(c.pitch) * c.largo + (dist - c.largo) * .16, oz - q * cp * c.largo); P.y = max(.45, P.y);
    if (c.foco > .001 && c.k >= 0) { // encuadre de la estación: la pantalla, su pieza y la guía a un lado
      const e = d.estaciones[c.k], f = c.foco * c.foco * (3 - 2 * c.foco), l = alto ? 10.4 : 10.1, sx = alto ? -.9 : .75, F = this.tF ||= V(), G = this.tG ||= V(); F.set(e.muro[0] + e.n[0] * l + e.t[0] * sx, alto ? 2.0 : 2.15, e.muro[1] + e.n[1] * l + e.t[1] * sx); G.set(e.muro[0] + e.n[0] * 1.2 + e.t[0] * (alto ? -.9 : .35), alto ? 1.55 : 1.90, e.muro[1] + e.n[1] * 1.2 + e.t[1] * (alto ? -.9 : .35)); P.lerp(F, f); T.lerp(G, f);
      if (cerca > 0) { const z = cerca * cerca * (3 - 2 * cerca), [w, h, by] = d.pantalla, tv = Math.tan(fov * PI / 360), as = this.m.w / this.m.h, l2 = max(h / 2 / tv, w / 2 / tv / as) * 1.12; F.set(e.pantalla[0] + e.n[0] * l2, by + h / 2, e.pantalla[1] + e.n[1] * l2); G.set(e.pantalla[0], by + h / 2, e.pantalla[1]); P.lerp(F, z); T.lerp(G, z); }
    }
    if (!c.listo) { c.p.copy(P); c.t.copy(T); c.listo = true; } else { const r = 1 - exp(-dt * 9); c.p.lerp(P, r); c.t.lerp(T, 1 - exp(-dt * 11)); }
    a.position.copy(c.p); let fv = fov + min(9, max(0, vel - PASEO) * 1.6) * (1 - c.foco), mira = c.t;
    if (c.vuelo) { // llegada desde el aire
      const w = c.vuelo; w.t = min(1, w.t + dt / w.dura); const e = w.t < .5 ? 4 * w.t ** 3 : 1 - (-2 * w.t + 2) ** 3 / 2, A = this.tA ||= V(), m = this.tM ||= V(); w.c.getPoint(e, A); a.position.copy(A).lerp(c.p, suave(.78, 1, e)); m.copy(w.m).lerp(c.t, suave(.25, .95, e)); mira = m; fv = mezcla(44, fov, e); if (w.t >= 1) { c.vuelo = null; w.fin?.(); } }
    if (abs(a.fov - fv) > .01) { a.fov = fv; a.updateProjectionMatrix(); } a.lookAt(mira); a.updateMatrixWorld();
  }
  /** Vuelo de llegada: de una vista aérea hasta quedar detrás de la guía. */
  vuela(dura, fin) { const c = this.cam, x = this.p.x, z = this.p.z, bajo = this.m.vueloBajo; c.vuelo = { t: 0, dura, fin, m: V(0, bajo ? 3.4 : 2.5, -2), c: new THREE.CatmullRomCurve3(bajo ? [V(-15, 4.9, 62), V(-9, 4.2, 52), V(-3, 3.0, z + 10), V(x, 2.2, z + 5.6)] : [V(-46, 27, 52), V(-25, 14.5, 49), V(-8, 6.2, z + 11), V(x, 2.2, z + 5.6)]) }; }
}
