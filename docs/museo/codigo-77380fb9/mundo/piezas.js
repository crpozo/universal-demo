// Las seis piezas de los podios: cada una cuenta su etapa sin texto. Se animan más cuando el visitante está cerca.
// Todas caben en un cilindro de 1 m de radio y 2,1 m de alto, con el origen en la tapa del podio.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { conSonda, nuevaSonda, suave, mezcla } from './mundo.js';

const { PI, sin, cos, sqrt, abs, max, min } = Math, TAU = PI * 2, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const TEAL = 0x2fc4aa, AZUL = 0x3f7dff, AMBAR = 0xf0a040;
const azar = s => { let a = s; return () => (a = (a * 16807) % 2147483647) / 2147483647; };
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = V(), S = V(1, 1, 1), C = new THREE.Color();

// tubo con un pulso de luz que lo recorre; corte < 1 lo deja sin llegar
const PULSO_V = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }';
const PULSO_F = 'varying vec2 vUv; uniform vec3 color; uniform float t, fuerza, corte, fase; void main(){ float x = fract(vUv.x - t + fase), p = exp(-pow((x - .5) * 7., 2.)); float fin = smoothstep(corte, corte - .12, vUv.x); gl_FragColor = vec4(color * (.55 + 1.9 * p) * fuerza, (.30 + .70 * p) * fin); \n#include <colorspace_fragment>\n}';
const pulso = (color, corte = 2, fase = 0) => new THREE.ShaderMaterial({ vertexShader: PULSO_V, fragmentShader: PULSO_F, uniforms: { color: { value: new THREE.Color(color) }, t: { value: 0 }, fuerza: { value: 1 }, corte: { value: corte }, fase: { value: fase } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false });
const cable = (pts, r, m, n = 48) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), n, r, 6), m);

function base(sonda) {
  const est = o => conSonda(new THREE.MeshStandardMaterial(o), sonda);
  return { est, blanco: est({ color: 0xdedfe0, roughness: .34 }), grafito: est({ color: 0x1c2027, roughness: .4, metalness: .3 }), acero: est({ color: 0xb9c0c8, roughness: .22, metalness: .9 }), brilla: c => new THREE.MeshBasicMaterial({ color: c, toneMapped: false }), vidrio: (c = 0xbfeee6, o = .22) => conSonda(new THREE.MeshPhysicalMaterial({ color: c, roughness: .04, transparent: true, opacity: o, metalness: 0, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false }), sonda) };
}
const pon = (g, geo, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); g.add(o); return o; };
function hojaTex(sem) { // una hoja con renglones, sin texto legible
  const c = document.createElement('canvas'); c.width = 128; c.height = 180; const g = c.getContext('2d'), r = azar(sem); g.fillStyle = '#fdfcf8'; g.fillRect(0, 0, 128, 180); g.fillStyle = '#c9ccd2'; for (let y = 34; y < 160; y += 11) g.fillRect(14, y, 50 + r() * 50, 4); g.fillStyle = sem % 2 ? '#e7a552' : '#8fa1bd'; g.fillRect(14, 14, 46, 9); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// 01 IA aislada: una laptop sola entre papeles que giran y cables ámbar que no llegan a nada
function aislada(m) {
  const g = new THREE.Group(), r = azar(7); pon(g, new RoundedBoxGeometry(1.0, .05, .62, 3, .02), m.blanco, 0, .62, 0); for (const x of [-.42, .42]) pon(g, new THREE.BoxGeometry(.05, .60, .5), m.grafito, x, .30, 0);
  pon(g, new RoundedBoxGeometry(.46, .018, .31, 2, .008), m.acero, 0, .655, .03); const t = pon(g, new RoundedBoxGeometry(.46, .30, .014, 2, .006), m.acero, 0, .80, -.165); t.rotation.x = -.28; const p = pon(t, new THREE.PlaneGeometry(.42, .26), m.brilla(0xffd9a0), 0, 0, .009);
  for (let i = 0; i < 3; i++) { const pila = pon(g, new THREE.BoxGeometry(.21, .05 + .06 * i, .29), m.blanco, [-.36, .37, .36][i], .67 + .03 * i, [.02, .06, -.16][i]); pila.rotation.y = r() - .5; }
  const n = 46, hojas = [1, 2].map(s => new THREE.InstancedMesh(new THREE.PlaneGeometry(.21, .295, 3, 1), m.est({ map: hojaTex(s), side: THREE.DoubleSide, roughness: .8 }), n / 2)); for (const h of hojas) { const q = h.geometry.attributes.position; for (let i = 0; i < q.count; i++) q.setZ(i, .02 * cos(q.getX(i) * 14)); h.geometry.computeVertexNormals(); h.frustumCulled = false; g.add(h); }
  const D = Array.from({ length: n }, () => [r(), r(), r(), r()]), hilos = Array.from({ length: 4 }, (_, i) => { const a = i / 4 * TAU + .6, pts = [V(cos(a) * .25, .75, sin(a) * .2)]; for (let j = 1; j < 7; j++) pts.push(V(cos(a + j * .9) * (.45 + .1 * r()), .75 + .22 * j * (.6 + .5 * r()), sin(a + j * .9) * (.45 + .1 * r()))); const u = pulso(AMBAR, .82, r()); g.add(cable(pts, .007, u, 70)); return u; });
  return { g, anda(h, c) { D.forEach(([a, b, d, e], i) => { const v = (.16 + .22 * e) * (1 + c * .9), w = a * TAU + h * v, R = .42 + .52 * b + .08 * sin(h * .7 + i); P.set(cos(w) * R, .75 + 1.25 * ((d + h * .035 * (1 + e)) % 1) + .06 * sin(h * 1.3 + i), sin(w) * R); Q.setFromEuler(E.set(sin(h * (.6 + a) + i) * 1.2, w, cos(h * (.5 + b) + i) * 1.1)); const y = (d + h * .035 * (1 + e)) % 1; M.compose(P, Q, S.setScalar(suave(0, .08, y) * suave(1, .9, y))); hojas[i % 2].setMatrixAt(i >> 1, M); }); hojas.forEach(x => x.instanceMatrix.needsUpdate = true); hilos.forEach((u, i) => { u.uniforms.t.value = h * .22; u.uniforms.fuerza.value = .7 + .6 * c + .2 * sin(h * 7 + i * 2) * sin(h * 3.1 + i); }); p.material.color.setRGB(1, .84, .60).multiplyScalar(.9 + .1 * sin(h * 2)); } };
}
// 02 Conectada: nueve sistemas unidos a un mismo núcleo
function conectada(m) {
  const g = new THREE.Group(), y = 1.12; pon(g, new THREE.CylinderGeometry(.05, .16, .55, 32), m.blanco, 0, .27, 0); const nuc = new THREE.Group(); nuc.position.y = y; g.add(nuc); const n = pon(nuc, new THREE.IcosahedronGeometry(.17, 4), m.brilla(0x7df0de)); pon(nuc, new THREE.SphereGeometry(.30, 40, 28), m.vidrio(0xaef3e6, .26)); const aro = pon(nuc, new THREE.TorusGeometry(.40, .012, 10, 72), m.acero); aro.rotation.x = PI / 2;
  const cub = new RoundedBoxGeometry(.21, .21, .21, 3, .04), tapa = new THREE.PlaneGeometry(.12, .12), col = [0x1d7044, 0x2f5fb3, 0x6f5bc9, 0xc8922e, 0x50978d, 0xd0596a, 0x3f7dff, 0x2b3a55, 0x44a5c9], S9 = [];
  for (let i = 0; i < 9; i++) { const a = i / 9 * TAU, h = [.0, .42, -.36][i % 3], R = .84 - abs(h) * .25, o = new THREE.Group(); o.position.set(cos(a) * R, y + h, sin(a) * R); pon(o, cub, m.blanco); for (let k = 0; k < 4; k++) { const f = pon(o, tapa, m.brilla(col[i])); f.rotation.y = k * PI / 2; f.position.set(sin(k * PI / 2) * .107, 0, cos(k * PI / 2) * .107); } g.add(o); const u = pulso(TEAL, 2, i * .13); g.add(cable([V(0, y, 0), V(cos(a + .25) * R * .55, y + h * .35 + .16, sin(a + .25) * R * .55), o.position.clone()], .011, u)); S9.push({ o, u, y: o.position.y }); }
  return { g, anda(h, c) { S9.forEach((s, i) => { s.o.rotation.y = h * .3 + i; s.u.uniforms.t.value = h * (i % 2 ? .55 : -.55) * (.8 + .5 * c); s.u.uniforms.fuerza.value = .75 + .55 * c; }); n.scale.setScalar(1 + .06 * sin(h * 2.4)); aro.rotation.z = h * .4; aro.rotation.x = PI / 2 + .35 * sin(h * .5); } };
}
// 03 Ve: una lente y una lámina de luz que recorre documentos y objetos; lo visto queda enmarcado
function ve(m) {
  const g = new THREE.Group(), cosas = []; const lente = new THREE.Group(); lente.position.set(0, 1.18, .30); g.add(lente); pon(lente, new THREE.TorusGeometry(.56, .045, 20, 80), m.grafito); pon(lente, new THREE.TorusGeometry(.50, .014, 12, 80), m.acero, 0, 0, .03); pon(lente, new THREE.CircleGeometry(.52, 60), m.vidrio(0xcfe2ff, .13)); pon(g, new THREE.CylinderGeometry(.03, .05, .62, 24), m.grafito, 0, .31, .30); pon(g, new THREE.CylinderGeometry(.24, .26, .04, 40), m.grafito, 0, .02, .30);
  const doc = pon(g, new THREE.BoxGeometry(.52, .72, .012), m.est({ map: hojaTex(2), roughness: .8 }), -.18, 1.22, -.22); doc.rotation.y = .16; const caja = pon(g, new RoundedBoxGeometry(.30, .26, .26, 2, .012), m.est({ color: 0xb98a56, roughness: .85 }), .36, .98, -.26); caja.rotation.y = -.3; const taza = pon(g, new THREE.CylinderGeometry(.075, .062, .16, 30), m.blanco, .34, 1.20, -.26); pon(g, new THREE.BoxGeometry(1.1, .03, .42), m.blanco, .06, .83, -.24); pon(g, new THREE.CylinderGeometry(.03, .03, .82, 16), m.acero, .06, .41, -.24);
  const lam = pon(g, new THREE.PlaneGeometry(1.35, .62), new THREE.ShaderMaterial({ vertexShader: PULSO_V, fragmentShader: 'varying vec2 vUv; uniform float f; void main(){ float b = exp(-pow((vUv.y - .5) * 9., 2.)); float l = smoothstep(0., .1, vUv.x) * smoothstep(1., .9, vUv.x); gl_FragColor = vec4(vec3(.25, .52, 1.) * (1. + 2. * b) * f, (.10 + .8 * b) * l); \n#include <colorspace_fragment>\n}', uniforms: { f: { value: 1 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, toneMapped: false }), .05, 1.2, -.20); lam.rotation.x = PI / 2;
  const marco = (x, yy, w, h) => { const q = new THREE.Group(), mm = new THREE.MeshBasicMaterial({ color: AZUL, transparent: true, toneMapped: false }); for (const a of [-1, 1]) for (const b of [-1, 1]) { pon(q, new THREE.BoxGeometry(w * .28, .012, .012), mm, a * w * .36, b * h / 2, 0); pon(q, new THREE.BoxGeometry(.012, h * .28, .012), mm, a * w / 2, b * h * .36, 0); } q.position.set(x, yy, -.06); g.add(q); cosas.push({ q, mm, y: yy }); }; marco(-.18, 1.22, .62, .82); marco(.35, 1.06, .42, .50);
  return { g, anda(h, c) { const f = (h * (.20 + .08 * c)) % 1, y = .82 + .86 * (f < .5 ? suave(0, .5, f) : suave(1, .5, f)); lam.position.y = y; lam.material.uniforms.f.value = .8 + .5 * c; cosas.forEach(k => { const d = suave(.55, .0, abs(y - k.y)); k.mm.opacity = .18 + .82 * d; k.q.scale.setScalar(1.12 - .12 * d); }); lente.rotation.y = .20 * sin(h * .4); } };
}
// 04 Habla: un campo de varillas que ondula con una voz ámbar que llega y una respuesta azul que vuelve
function habla(m) {
  const g = new THREE.Group(), n = 217, geo = new THREE.CapsuleGeometry(.016, 1, 4, 10), o = new THREE.InstancedMesh(geo, m.est({ color: 0xbfc6d0, roughness: .30, metalness: .25 }), n), luz = new THREE.InstancedMesh(new THREE.SphereGeometry(.026, 12, 8), new THREE.MeshBasicMaterial({ toneMapped: false }), n); o.frustumCulled = luz.frustumCulled = false; g.add(o, luz);
  const D = [[0, 0]]; for (let a = 1; a <= 8; a++) for (let i = 0; i < 6 * a; i++) { const t = i / (6 * a) * TAU; D.push([cos(t) * a * .108, sin(t) * a * .108]); } const am = new THREE.Color(AMBAR), az = new THREE.Color(0x4fa0ff), bl = new THREE.Color(0xf1f3f6); pon(g, new THREE.CylinderGeometry(.94, .94, .05, 64), m.grafito, 0, .025, 0);
  return { g, anda(h, c) { const f = (h * .16) % 1, voz = suave(0, .08, f) * suave(.48, .40, f), res = suave(.50, .58, f) * suave(.98, .90, f); D.slice(0, n).forEach(([x, z], i) => { const r = sqrt(x * x + z * z), a = Math.atan2(z, x), w1 = sin(x * 7 + h * 5.2) * sin(z * 5 - h * 2.3 + x * 3), w2 = sin(r * 13 - h * 6.0), v = voz * (.5 + .5 * w1) + res * (.5 + .5 * w2) + .16 * (1 + sin(a * 3 + r * 6 + h)), y = .16 + (.95 - .55 * r) * (.22 + .85 * v) * (.75 + .35 * c); P.set(x, .05 + y / 2, z); M.compose(P, Q.identity(), S.set(1, y, 1)); o.setMatrixAt(i, M); P.y = .05 + y + .02; M.compose(P, Q, S.setScalar(1 + .7 * v)); luz.setMatrixAt(i, M); C.copy(bl).lerp(am, min(1, voz * (.35 + w1))).lerp(az, max(0, min(1, res * (.35 + w2)))); luz.setColorAt(i, C.multiplyScalar(1 + .5 * v)); }); o.instanceMatrix.needsUpdate = luz.instanceMatrix.needsUpdate = true; luz.instanceColor.needsUpdate = true; } };
}
// 05 Propone: ideas dispersas que se juntan y forman una pieza nueva
function propone(m) {
  const n = 1500, r = azar(31), g = new THREE.Group(), geo = new THREE.BufferGeometry(), a = new Float32Array(n * 3), b = new Float32Array(n * 3), s = new Float32Array(n), nudo = new THREE.TorusKnotGeometry(.34, .105, 220, 20, 2, 3), q = nudo.attributes.position;
  for (let i = 0; i < n; i++) { const t = r() * TAU, y = r(), R = .35 + .6 * sqrt(r()); a.set([cos(t) * R, .15 + y * 1.9, sin(t) * R], i * 3); const j = (r() * q.count) | 0; b.set([q.getX(j), 1.12 + q.getY(j), q.getZ(j)], i * 3); s[i] = r(); }
  geo.setAttribute('position', new THREE.BufferAttribute(a, 3)); geo.setAttribute('fin', new THREE.BufferAttribute(b, 3)); geo.setAttribute('sem', new THREE.BufferAttribute(s, 1));
  const mat = new THREE.ShaderMaterial({ uniforms: { h: { value: 0 }, k: { value: 0 }, alto: { value: 700 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, vertexShader: 'attribute vec3 fin; attribute float sem; uniform float h, k, alto; varying vec3 vC; varying float vA; void main(){ float e = smoothstep(sem * .5, sem * .5 + .5, k); vec3 p = position + .10 * vec3(sin(h * .6 + sem * 40.), sin(h * .5 + sem * 70.), cos(h * .55 + sem * 55.)); float g = h * .25 + (1. - e) * .8; vec3 f = vec3(fin.x * cos(g) + fin.z * sin(g), fin.y, -fin.x * sin(g) + fin.z * cos(g)); p = mix(p, f, e); vC = mix(mix(vec3(1., .66, .28), vec3(.62, .50, .98), step(.45, sem)), vec3(.30, .92, .84), e * .85); vA = mix(.55 + .4 * sin(h * 2. + sem * 90.), .95, e); vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v; gl_PointSize = clamp(alto * mix(.022, .013, e) / -v.z, 1., 22.); }', fragmentShader: 'varying vec3 vC; varying float vA; void main(){ float d = length(gl_PointCoord - .5); float x = smoothstep(.5, .0, d); gl_FragColor = vec4(vC * (.7 + 1.3 * x), x * vA); \n#include <colorspace_fragment>\n}' });
  const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; g.add(pts); const v = pon(g, nudo, m.vidrio(0xa8f5ea, .30), 0, 1.12, 0); pon(g, new THREE.CylinderGeometry(.30, .34, .05, 48), m.grafito, 0, .025, 0); const aro = pon(g, new THREE.TorusGeometry(.32, .010, 8, 64), m.brilla(0x9a7bea), 0, .055, 0); aro.rotation.x = PI / 2;
  return { g, anda(h, c, alto) { const f = (h * .085) % 1, k = suave(.10, .46, f) * suave(.98, .84, f); mat.uniforms.h.value = h; mat.uniforms.k.value = k; mat.uniforms.alto.value = alto; v.rotation.y = h * .25; v.material.opacity = .38 * suave(.75, 1, k); v.visible = k > .7; } };
}
// 06 Toda la empresa: la ciudad de la empresa, unida por una sola red
function empresa(m) {
  const g = new THREE.Group(), r = azar(12), n = 84, o = new THREE.InstancedMesh(new RoundedBoxGeometry(1, 1, 1, 2, .05), m.blanco, n), puntas = []; let i = 0; pon(g, new THREE.CylinderGeometry(.98, 1.0, .05, 72), m.blanco, 0, .025, 0);
  while (i < n) { const x = (r() * 2 - 1) * .86, z = (r() * 2 - 1) * .86, R = sqrt(x * x + z * z); if (R > .86 || R < .30) continue; const X = Math.round(x / .15) * .15, Z = Math.round(z / .15) * .15, h = .08 + .38 * r() * (1.1 - R); P.set(X, .05 + h / 2, Z); M.compose(P, Q.identity(), S.set(.085 + .03 * r(), h, .085 + .03 * r())); o.setMatrixAt(i++, M); if (r() < .16 && puntas.length < 11) puntas.push(V(X, .05 + h, Z)); } g.add(o);
  for (let k = 0; k < 7; k++) { const w = .36 - .022 * k; const q = pon(g, new RoundedBoxGeometry(w, .125, w, 3, .02), m.blanco, 0, .12 + k * .165, 0); q.rotation.y = k * .11; const l = pon(g, new THREE.BoxGeometry(w * .93, .034, w * .93), m.brilla(k % 2 ? 0x8fe9dc : 0xffe2b0), 0, .20 + k * .165, 0); l.rotation.y = k * .11; }
  const cima = V(0, 1.34, 0), A = puntas.map((p, k) => { const u = pulso(k % 3 ? AZUL : TEAL, 2, r()), d = p.clone().multiplyScalar(.5); g.add(cable([cima, V(d.x, 1.45 + .3 * r(), d.z), p], .0075, u)); return u; }), b = pon(g, new THREE.SphereGeometry(.045, 20, 14), m.brilla(0x7df0de), 0, 1.36, 0);
  const giro = new THREE.Group(); giro.add(...g.children); g.add(giro); return { g, anda(h, c) { giro.rotation.y = h * .10; A.forEach((u, k) => { u.uniforms.t.value = h * .45; u.uniforms.fuerza.value = .8 + .5 * c; }); b.scale.setScalar(1 + .25 * sin(h * 2.6)); } };
}

// El aro de salida: «¿Y tu empresa?»
function portico(m) {
  const g = new THREE.Group(); pon(g, new THREE.CylinderGeometry(1.15, 1.2, .10, 64), m.blanco, 0, .05, 0); const a = new THREE.Group(); a.position.y = 1.75; g.add(a); pon(a, new THREE.TorusGeometry(1.42, .075, 24, 120), m.blanco); const l = pon(a, new THREE.TorusGeometry(1.33, .018, 10, 120), m.brilla(0x4fe6d0));
  const f = pon(a, new THREE.CircleGeometry(1.33, 72), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, uniforms: { h: { value: 0 } }, vertexShader: PULSO_V, fragmentShader: 'varying vec2 vUv; uniform float h; void main(){ vec2 p = (vUv - .5) * 2.; float r = length(p), a = atan(p.y, p.x); float w = sin(r * 16. - h * 2.2 + sin(a * 3. + h * .6) * 1.4) * .5 + .5; float b = smoothstep(.55, 1., r); vec3 c = mix(vec3(.45, .82, .92), vec3(.22, .88, .78), w); gl_FragColor = vec4(c * (.8 + .7 * b), (.10 + .13 * w + .42 * b)); \n#include <colorspace_fragment>\n}' }));
  return { g, anda(h) { f.material.uniforms.h.value = h; l.material.color.setRGB(.31, .92, .82).multiplyScalar(1 + .15 * sin(h * 2)); } };
}

export class Piezas {
  constructor(mundo) {
    this.m = mundo; this.L = [aislada, conectada, ve, habla, propone, empresa].map((f, k) => {
      const e = mundo.d.estaciones[k], s = nuevaSonda(), p = f(base(s)); mundo.sondea(e.podio[0] + e.n[0] * 1.6, e.podio[1] + e.n[1] * 1.6, s); p.g.position.set(e.podio[0], .44, e.podio[1]); p.g.rotation.y = Math.atan2(e.n[0], e.n[1]); mundo.escena.add(p.g); return { ...p, s, x: e.podio[0], z: e.podio[1], sx: e.podio[0] + e.n[0] * 1.6, sz: e.podio[1] + e.n[1] * 1.6, c: 0 };
    });
    const s = nuevaSonda(), [x, z] = mundo.d.portico, p = portico(base(s)); p.g.position.set(x, 0, z); p.g.rotation.y = Math.atan2(-x, 27 - z); mundo.sondea(x, z, s); mundo.escena.add(p.g); this.L.push({ ...p, s, x, z, sx: x, sz: z, c: 0 });
  }
  avanzar(dt, h, x, z) {
    const cam = this.m.camara.position; for (const p of this.L) { const d = Math.hypot(p.x - x, p.z - z), a = suave(9, 4.5, d); p.c += (a - p.c) * min(1, dt * 3); this.m.sondea(p.sx, p.sz, p.s, dt * 4); p.g.visible = true; if (Math.hypot(p.x - cam.x, p.z - cam.z) < 34) p.anda(h, p.c, this.m.r.domElement.height); }
  }
}
