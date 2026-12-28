// Sala circular del museo: luz horneada con Cycles (cinematics/museo), reflejos y resplandor de las pantallas en vivo.
// Interfaz en cinematics/CONTRATO.md. Metros, Y hacia arriba; la obra k se ve al girar k·60° a la derecha.
// Las medidas coinciden con cinematics/museo/sala.py: si cambian aquí, hay que volver a hornear.
import * as THREE from 'three';

const { PI, sin, cos, tan, max, min, abs, round, hypot } = Math, TAU = PI * 2, SEXTO = PI / 3;
const A = 6.5, P = 12, H = 3.6, HM = 3.84, FOSO = .16, RL = 5.03, HL = 3.66, RC = 4.79, HV = 3.88, ZOC = .035;
const W = 6.4, HP = 2.95, Y0 = .31, D = 6.1, DR = 6.2, ER = .97, OJO = 1.46, MARCO = .064, FONDO = .08;
const AI = W - 2 * MARCO, AH = HP - 2 * MARCO, RAZON = 2.2, TV = tan(45.5 * PI / 180) * 9 / 16;
const radio = t => { let s = 0; for (let k = 0; k < 6; k++) s += max(0, cos(t - k * SEXTO)) ** P; return A / s ** (1 / P); };
const mezcla = (a, b, t) => a + (b - a) * t, paso = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

// ---------------------------------------------------------------- sombreadores
const COMUN = /* glsl */`
precision highp float;
uniform float salida;                       // 1: pantalla (sRGB), 0: textura intermedia (lineal)
float azar(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
vec3 aLineal(vec3 c){ return mix(c / 12.92, pow((c + .055) / 1.055, vec3(2.4)), step(.04045, c)); }
vec3 aSRGB(vec3 c){ c = clamp(c, 0., 1.); return mix(c * 12.92, 1.055 * pow(c, vec3(1. / 2.4)) - .055, step(.0031308, c)); }
vec3 hombro(vec3 c){ return mix(c, .78 + .2 * (1. - exp(-(c - .78) / .2)), step(.78, c)); }   // las luces altas se doblan antes de quemarse
void sacar(vec3 c){ if (salida > .5) { c = aSRGB(c) + (azar(gl_FragCoord.xy) + azar(gl_FragCoord.yx + 37.) - 1.) / 255.; } gl_FragColor = vec4(c, 1.); }
vec3 luz(sampler2D m, vec2 p){ vec3 c = texture2D(m, p).rgb; return c * c * 1.21; }           // los mapas guardan raíz cuadrada
`;
const VERT = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN;
void main(){ vUv = uv; vP = position; vN = normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`;

const MURO = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN; uniform sampler2D mapa, detalle, brillo; uniform vec4 panel[6];   // giro, avance, medio ancho, medio alto
void main(){
  vec3 c = luz(mapa, vUv); float s = vUv.x * 41.6;
  float g = texture2D(detalle, vec2(s, vP.y) / 2.7).r - .5, m = texture2D(detalle, vec2(s, vP.y) * vec2(.083, .11) + .31).r - .5;
  float raso = smoothstep(2.9, 3.62, vP.y);                          // la luz del foso roza el muro y descubre el relieve
  c *= 1. + g * mix(.07, .20, raso) + m * .055;
  float som = 1.;
  for (int k = 0; k < 6; k++) { float a = panel[k].y; if (a > .001) {   // la obra que se adelanta despega su sombra
    vec2 q = vec2(cos(panel[k].x) * vP.x + sin(panel[k].x) * vP.z, vP.y - ${(Y0 + HP / 2).toFixed(3)} + .05); float f = sin(panel[k].x) * vP.x - cos(panel[k].x) * vP.z;
    if (f > 0.) { vec2 e = max(abs(q) - panel[k].zw, 0.); som *= 1. - a * .22 * exp(-length(e) / .11) * smoothstep(1.9, .9, q.y); } } }
  c = c * som + texture2D(brillo, vec2(vUv.x, vP.y / ${HM})).rgb * vec3(.76, .705, .675);
  sacar(hombro(c));
}`;

const TECHO = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN; uniform sampler2D mapa, detalle, brillo; uniform vec2 franja; uniform float tipo;
float linea(float d, float a){ float w = fwidth(d) + 1e-5; return clamp((a - abs(d)) / w + .5, 0., 1.) * min(1., 2. * a / w); }
void main(){
  vec3 c = luz(mapa, vec2(vUv.x, mix(franja.x, franja.y, vUv.y))); float r = length(vP.xz);
  c *= 1. + (texture2D(detalle, vP.xz / 2.3).r - .5) * .035 + (texture2D(detalle, vP.xz * .071).r - .5) * .05;
  if (tipo < .5) {
    c *= 1. - .55 * linea(r - 5.62, .008);                           // junta de sombra
    float a = atan(vP.x, -vP.z), s = ${(TAU / 24).toFixed(6)}; vec2 q = vec2((mod(a, s) - s * .5) * r, r - 5.95); float d = length(q), w = fwidth(d) + 1e-5;
    float aro = clamp((.047 - d) / w + .5, 0., 1.), hoyo = clamp((.036 - d) / w + .5, 0., 1.);
    c = mix(c, c * 1.08, aro); c = mix(c, vec3(.035, .033, .032) + .05 * smoothstep(-.03, .036, q.y), hoyo);   // luminarias empotradas, apagadas de día
    c += texture2D(brillo, vP.xz / 14.4 + .5).rgb * .72;
  }
  sacar(hombro(c));
}`;

const PISO = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN; uniform sampler2D mapa, detalle, concreto, brillo, espejo; uniform vec2 lienzo, medida; uniform vec3 ojo; uniform float foco, taps;
float linea(float d, float a){ float w = fwidth(d) + 1e-5; return clamp((a - abs(d)) / w + .5, 0., 1.) * min(1., 2. * a / w); }
void main(){
  vec2 p = vP.xz, m = p / 14.4 + .5; vec3 k = texture2D(concreto, m).rgb; float fino = texture2D(detalle, p / 1.9).g - .5, r = length(p);
  float tono = (k.r - .5) * .62 + fino * .10, liso = k.g;             // mancha, y zonas más o menos pulidas
  float junta = linea(r - 5.62, .006);                                                      // filete de bronce, a plomo con la junta del techo
  vec3 dif = luz(mapa, m) * (1. + tono) * mix(vec3(1.012, 1., .985), vec3(.985, 1., 1.02), k.b); dif += texture2D(brillo, m).rgb * vec3(.44, .415, .40) * (1. + tono);
  vec3 v = p.xyy - ojo; v.y = -ojo.y; v.z = p.y - ojo.z; float c = length(v); v /= c; float sa = -v.y;             // rayo del ojo al piso
  vec2 n = normalize(v.xz); float pn = dot(p, n), alMuro = -pn + sqrt(max(pn * pn - r * r + 39.7, .01));
  float d = min(alMuro / max(length(v.xz), .05), ${H} / sa), abre = mix(.125, .055, liso) * d / (c + d);          // la mancha del reflejo crece con la distancia
  float sv = abre * foco, sh = sv * max(sa, .12) * 1.15; vec2 uv = gl_FragCoord.xy / lienzo;
  uv += (vec2(texture2D(detalle, p * .19).r, texture2D(detalle, p * .19 + .5).r) - .5) * vec2(.010, .03) * d / (c + d);
  float lod = log2(max(max(sh * 2.2, sv * 3.4 / taps) * medida.y, 1.)), j = azar(gl_FragCoord.xy); vec3 e = vec3(0.); float t = 0.;
  for (float i = 0.; i < 16.; i++) { if (i >= taps) break; float x = ((i + j) / taps) * 2. - 1., g = exp(-x * x * 2.6); e += g * textureLod(espejo, uv + vec2(0., x * 1.9 * sv), lod).rgb; t += g; }
  float f = .05 + .95 * pow(1. - sa, 5.); f *= mix(.62, 1.05, liso);
  vec3 col = dif * (1. - f * .85) + e / t * f; col = mix(col, vec3(.10, .082, .066) + e / t * .30, junta * .8);
  sacar(hombro(col));
}`;

const LISO = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN; uniform vec3 color; attribute_none
void main(){ sacar(color); }`.replace('attribute_none', '');

const ANILLO = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN;
void main(){ float y = vP.y - ${H}, w = fwidth(y) + 1e-5; float l = clamp((y - .012) / w + .5, 0., 1.) * clamp((.052 - y) / w + .5, 0., 1.); sacar(mix(vec3(.60, .52, .47), vec3(.975, .90, .815), l)); }`;

const CIELO = /* glsl */`
varying vec3 vL, vP; uniform sampler2D mapa;
void main(){ vec3 d = normalize(vL); float r = acos(clamp(d.y, 0., 1.)) / ${(PI / 2).toFixed(6)}; vec2 q = normalize(d.xz + 1e-6) * r * .5 + .5; sacar(aLineal(texture2D(mapa, q).rgb)); }`;
const CIELO_V = /* glsl */`
varying vec3 vL, vP; uniform vec3 ojo; void main(){ vP = position; vL = position - ojo; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`;

const METAL = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN;
void main(){ vec3 n = normalize(vN); float baja = clamp(-n.y, 0., 1.), alto = clamp((vP.y - ${HV}) / .17, 0., 1.);
  vec3 lado = mix(vec3(.20, .225, .285), vec3(.42, .50, .64), alto) * (.8 + .2 * n.x); sacar(mix(lado, vec3(.165, .168, .185), baja)); }`;

const MARCOS = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN; uniform float giro; uniform vec3 ojo;
void main(){ vec3 n = normalize(vN); float arriba = n.y * .5 + .5;
  vec3 amb = mix(vec3(.40, .37, .35), vec3(.92, .88, .86), smoothstep(.35, 1., arriba)); float f = .045 + .10 * pow(1. - abs(n.z), 3.);
  sacar(vec3(.0085, .0082, .0080) * (1. + 2. * arriba) + amb * f * .42); }`;

const PANTALLA = /* glsl */`
varying vec2 vUv; varying vec3 vP, vN; uniform sampler2D imagen; uniform vec4 corte; uniform float hay;
void main(){ vec3 c = hay > .5 ? aLineal(texture2D(imagen, vUv * corte.xy + corte.zw).rgb) : vec3(.012, .013, .016);
  vec2 e = min(vUv, 1. - vUv) * vec2(${AI.toFixed(3)}, ${AH.toFixed(3)}); float lado = min(e.x, e.y), sup = (1. - vUv.y) * ${AH.toFixed(3)};
  c *= (1. - .55 * exp(-sup / .014)) * (1. - .35 * exp(-lado / .008)); sacar(c); }`;                 // sombra del marco sobre la imagen

const TRIANGULO = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;
const COLORES = /* glsl */`
varying vec2 vUv; uniform sampler2D imagen; uniform vec4 corte; uniform float hay, nivel;
void main(){ vec3 c = vec3(0.); if (hay > .5) for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) c += aLineal(textureLod(imagen, (vUv + (vec2(i, j) - 1.5) * vec2(.0625, .125)) * corte.xy + corte.zw, nivel).rgb); gl_FragColor = vec4(c / 16., 1.); }`;
const RESPLANDOR = /* glsl */`
varying vec2 vUv; uniform sampler2D colores; uniform float modo; uniform vec4 panel[6]; uniform float lejos[6];
float muro(float t){ float s = 0.; for (int k = 0; k < 6; k++) s += pow(max(0., cos(t - float(k) * ${SEXTO.toFixed(6)})), ${P.toFixed(1)}); return ${A.toFixed(2)} / pow(s, ${(1 / P).toFixed(6)}); }
void main(){ vec3 p, n;
  if (modo < .5) { p = vec3((vUv.x - .5) * 14.4, 0., (vUv.y - .5) * 14.4); n = vec3(0., 1., 0.); }
  else if (modo < 1.5) { float t = vUv.x * ${TAU.toFixed(6)}, r = muro(t); p = vec3(sin(t) * r, vUv.y * ${HM}, -cos(t) * r); n = vec3(-sin(t), 0., cos(t)); }
  else { p = vec3((vUv.x - .5) * 14.4, ${H.toFixed(2)}, (vUv.y - .5) * 14.4); n = vec3(0., -1., 0.); }
  vec3 e = vec3(0.);
  for (int k = 0; k < 6; k++) { float g = panel[k].x; vec3 q = vec3(-sin(g), 0., cos(g)), x = vec3(cos(g), 0., sin(g));
    for (int i = 0; i < 4; i++) for (int j = 0; j < 2; j++) {
      vec3 c = -q * lejos[k] + x * (float(i) - 1.5) * ${(AI / 4).toFixed(4)}; c.y = ${(Y0 + HP / 2).toFixed(3)} + (float(j) - .5) * ${(AH / 2).toFixed(4)};
      vec3 d = c - p; float d2 = dot(d, d) + .35; d /= sqrt(d2); float f = max(dot(d, n), 0.) * max(-dot(d, q), 0.) / d2;
      e += f * texelFetch(colores, ivec2(k * 4 + i, j), 0).rgb; } }
  gl_FragColor = vec4(e * ${(AI * AH / 8 / PI).toFixed(5)}, 1.); }`;

// ---------------------------------------------------------------- geometría
function rejilla(f, nu, nv, hacia = [0, 1.5, 0]) {
  const p = [], q = [], x = []; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) { p.push(...f(i / nu, j / nv)); q.push(i / nu, j / nv); }
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = j * (nu + 1) + i, b = a + nu + 1; x.push(a, a + 1, b + 1, a, b + 1, b); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(q, 2)); g.setIndex(x); g.computeVertexNormals();
  return g;
}
const polar = (r, y) => (u, v) => { const t = u * TAU, q = typeof r === 'function' ? r(t, v) : r; return [sin(t) * q, typeof y === 'function' ? y(v) : y, -cos(t) * q]; };

function geometriaMarco() {
  // contorno del perfil: [entrada desde el borde exterior, profundidad]; el frente queda en z=0 y mira al centro
  const b = .005, L = [[0, -FONDO], [0, -b], [b * .3, -b * .3], [b, 0], [MARCO - b, 0], [MARCO - b * .3, -b * .3], [MARCO, -b], [MARCO, -.022]], p = [], n = [], x = [];
  const lados = [[1, 0], [0, 1], [-1, 0], [0, -1]];                    // normal exterior de cada lado
  for (const [nx, ny] of lados) for (let i = 0; i < L.length - 1; i++) {
    const [a, za] = L[i], [c, zc] = L[i + 1], dz = zc - za, da = c - a, l = hypot(dz, da) || 1, o = p.length / 3;
    for (const [e, z] of [[a, za], [c, zc]]) for (const s of [-1, 1]) { const w = W / 2 - e, h = HP / 2 - e; p.push(nx ? nx * w : -ny * s * w, ny ? ny * h : nx * s * h, z); n.push(nx * dz / l, ny * dz / l, da / l); }
    x.push(o, o + 1, o + 3, o, o + 3, o + 2);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(p.length / 3 * 2), 2)); g.setIndex(x); return g;
}

// ---------------------------------------------------------------- sala
export class Sala {
  /** renderer: WebGLRenderer creado con antialias. opciones.calidad: 'alta' | 'media' (por defecto, media en móviles). */
  constructor(renderer, opciones = {}) {
    this.r = renderer; this.base = opciones.base || new URL('./', import.meta.url).href; this.calidad = opciones.calidad || (matchMedia?.('(pointer: coarse)').matches ? 'media' : 'alta');
    this.escena = new THREE.Scene(); this.escena.background = null; this.camara = new THREE.PerspectiveCamera(60, 16 / 9, .1, 60); this.camara.rotation.order = 'YXZ';
    this.cuarto = new THREE.Group(); this.escena.add(this.cuarto);     // todo menos el piso: se voltea para dibujar el reflejo
    this.subir = 0;                                                    // corre el encuadre hacia arriba (fracción del alto), útil en vertical
    this.vista = { giro: 0, activo: 0, acercar: 0, dx: 0, dy: 0 }; this.paneles = []; this.salida = { value: 1 };
    this.uPanel = { value: Array.from({ length: 6 }, () => new THREE.Vector4()) }; this.uLejos = { value: new Array(6).fill(D) }; this.uOjo = { value: new THREE.Vector3(0, OJO, 0) }; this.uOjoL = { value: new THREE.Vector3(0, OJO, 0) };
    const gris = (r, g, b) => { const t = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1); t.needsUpdate = true; return t; };
    this.t = { muro: { value: gris(165, 156, 154) }, techo: { value: gris(163, 150, 142) }, piso: { value: gris(150, 143, 142) }, detalle: { value: gris(128, 128, 128) }, concreto: { value: gris(128, 128, 128) }, cielo: { value: gris(200, 225, 250) } };
    const media = (w, h, op = {}) => new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, depthBuffer: false, ...op });
    this.espejo = media(960, 540, { depthBuffer: true, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
    this.colores = media(24, 2, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); this.brillo = [media(96, 96), media(192, 24), media(48, 48)]; this.brillo[1].texture.wrapS = THREE.RepeatWrapping;
    this.#construir(); this.poner({ giro: 0, activo: 0, acercar: 0 }); this.tamano(renderer.domElement.clientWidth || 1280, renderer.domElement.clientHeight || 720, renderer.getPixelRatio());
  }

  #mat(frag, uniforms = {}, vert = VERT) { return new THREE.ShaderMaterial({ vertexShader: vert, fragmentShader: COMUN + frag, uniforms: { salida: this.salida, ...uniforms }, side: THREE.DoubleSide }); }
  #pon(g, m, en = this.cuarto) { const o = new THREE.Mesh(g, m); o.frustumCulled = false; en.add(o); return o; }

  #construir() {
    const { t } = this, U = 288, techo = (tipo, a, b) => this.#mat(TECHO, { mapa: t.techo, detalle: t.detalle, brillo: { value: this.brillo[2].texture }, franja: { value: new THREE.Vector2(a, b) }, tipo: { value: tipo } });
    this.#pon(rejilla(polar(q => radio(q), v => ZOC + v * (HM - ZOC)), U, 1), this.#mat(MURO.replace('vec3 c = luz(mapa, vUv)', `vec3 c = luz(mapa, vec2(vUv.x, vP.y / ${HM}))`), { mapa: t.muro, detalle: t.detalle, brillo: { value: this.brillo[1].texture }, panel: this.uPanel }));
    this.#pon(rejilla(polar(q => radio(q) - .012, v => v * ZOC), U, 1), this.#mat(LISO, { color: { value: new THREE.Color().setRGB(.062, .055, .050) } }));
    this.#pon(rejilla(polar(q => radio(q) - .012 * 1, v => ZOC), U, 1), this.#mat(LISO, { color: { value: new THREE.Color().setRGB(.30, .27, .25) } })).visible = false;
    // franjas del mapa de techo: ver componer.py
    this.#pon(rejilla(polar((q, v) => RL + v * (radio(q) - FOSO - RL), H), U, 1), techo(0, .5 / 128, 63.5 / 128));
    this.#pon(rejilla(polar((q, v) => RC + v * (RL - RC), HL), U, 1), techo(1, 72.5 / 128, 87.5 / 128));
    this.#pon(rejilla(polar(RC, v => HL + v * (HV - HL)), U, 1), techo(2, 96.5 / 128, 127.5 / 128));
    this.#pon(rejilla(polar(q => radio(q) - FOSO, v => H + v * (HM - H)), U, 1), this.#mat(LISO, { color: { value: new THREE.Color().setRGB(.9, .78, .68) } }));
    this.#pon(rejilla(polar(RL, v => H + v * (HL - H)), U, 1), this.#mat(ANILLO));
    // claraboya: perfiles, aros y cielo
    const metal = this.#mat(METAL), aro = (r0, r1, y0, y1) => this.#pon(rejilla(polar((q, v) => r0 + v * (r1 - r0), v => y0 + v * (y1 - y0)), 144, 1), metal);
    for (const [r, a, h] of [[.9, .06, .17], [2.85, .06, .17], [RC - .045, .045, .05]]) { const y = HV + .004; aro(r, r + a, y, y); aro(r, r, y, y + h); aro(r + a, r + a, y, y + h); }
    const viga = new THREE.BoxGeometry(.06, .17, RC - .9); for (let k = 0; k < 18; k++) { const g = viga.clone(), a = k * TAU / 18; g.translate(0, HV + .089, -(RC + .9) / 2); g.rotateY(-a); this.#pon(g, metal); }
    this.#pon(new THREE.CircleGeometry(RC + .5, 72).rotateX(PI / 2).translate(0, HV + .19, 0), this.#mat(CIELO, { mapa: t.cielo, ojo: this.uOjoL }, CIELO_V));
    // obras
    const marco = geometriaMarco(), hoja = new THREE.PlaneGeometry(AI, AH), negro = this.#mat(MARCOS);
    for (let k = 0; k < 6; k++) {
      const g = new THREE.Group(), m = this.#mat(PANTALLA, { imagen: { value: null }, corte: { value: new THREE.Vector4(1, 1, 0, 0) }, hay: { value: 0 } }); this.#pon(marco, negro, g); const o = this.#pon(hoja, m, g); o.position.z = -.018; o.userData.obra = k;
      g.rotation.y = -k * SEXTO; this.cuarto.add(g); this.paneles.push({ g, m, o });
    }
    // piso
    this.piso = this.#pon(rejilla((u, v) => { const q = u * TAU, r = v * radio(q); return [sin(q) * r, 0, -cos(q) * r]; }, 144, 8), this.#mat(PISO, { mapa: t.piso, detalle: t.detalle, concreto: t.concreto, brillo: { value: this.brillo[0].texture }, espejo: { value: this.espejo.texture }, lienzo: { value: new THREE.Vector2() }, medida: { value: new THREE.Vector2() }, ojo: this.uOjo, foco: { value: 1 }, taps: { value: this.calidad === 'alta' ? 14 : 8 } }), this.escena);
    // pases pequeños
    this.lamina = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)).setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2))); this.lamina.frustumCulled = false; this.plana = new THREE.Scene(); this.plana.add(this.lamina); this.camPlana = new THREE.Camera();
    const pase = (f, u) => new THREE.ShaderMaterial({ vertexShader: TRIANGULO, fragmentShader: COMUN + f, uniforms: { salida: { value: 0 }, ...u }, depthTest: false, depthWrite: false });
    this.mColores = pase(COLORES, { imagen: { value: null }, corte: { value: null }, hay: { value: 0 }, nivel: { value: 5 } }); this.mBrillo = pase(RESPLANDOR, { colores: { value: this.colores.texture }, modo: { value: 0 }, panel: this.uPanel, lejos: this.uLejos });
  }

  /** Descarga las texturas de la sala. progreso recibe 0..1. */
  async cargar(progreso = () => {}) {
    const c = new THREE.TextureLoader(), rep = THREE.RepeatWrapping, an = min(8, this.r.capabilities.getMaxAnisotropy()), L = [['muro', 'luz-muro.webp', { wrapS: rep }], ['techo', 'luz-techo.webp', { wrapS: rep }], ['piso', 'luz-piso.webp', {}], ['detalle', 'detalle.webp', { wrapS: rep, wrapT: rep, mip: 1 }], ['concreto', 'concreto.webp', { mip: 1 }], ['cielo', 'cielo.webp', { mip: 1 }]]; let n = 0;
    await Promise.all(L.map(async ([k, f, o]) => { const x = await c.loadAsync(this.base + f); x.colorSpace = THREE.NoColorSpace; x.wrapS = o.wrapS || THREE.ClampToEdgeWrapping; x.wrapT = o.wrapT || THREE.ClampToEdgeWrapping; x.generateMipmaps = !!o.mip; x.minFilter = o.mip ? THREE.LinearMipmapLinearFilter : THREE.LinearFilter; x.anisotropy = o.mip ? an : 1; this.t[k].value = x; this.r.initTexture(x); progreso(++n / L.length); }));
    return this;
  }

  /** giro: posición continua en obras (0..6, puede pasarse y vuelve). acercar: 0 en el centro, 1 la obra activa llena la vista. dx, dy: paralaje leve, -1..1. */
  poner(v) { Object.assign(this.vista, v); this.#mover(); }

  /** Cuelga una textura o video en la obra k. La sala lee los colores tal cual y recorta a 2,2:1. null la apaga. */
  pantalla(k, tex) {
    const p = this.paneles[k]; p.tex = tex; p.m.uniforms.hay.value = 0; p.ancho = 0; if (!tex) return;
    if (tex.colorSpace !== THREE.NoColorSpace || !tex.generateMipmaps) { tex.colorSpace = THREE.NoColorSpace; tex.generateMipmaps = true; tex.needsUpdate = !tex.isVideoTexture || tex.image?.readyState >= 2; }
    tex.minFilter = THREE.LinearMipmapLinearFilter; tex.magFilter = THREE.LinearFilter; tex.anisotropy = min(4, this.r.capabilities.getMaxAnisotropy()); p.m.uniforms.imagen.value = tex; this.#recortar(p);
  }
  #recortar(p) {
    const i = p.tex?.image, w = i?.videoWidth || i?.naturalWidth || i?.width || 0, h = i?.videoHeight || i?.naturalHeight || i?.height || 0; if (!w || !h || (i.readyState !== undefined && i.readyState < 2)) return;
    p.m.uniforms.hay.value = 1; if (p.ancho === w) return; p.ancho = w; const a = w / h, q = AI / AH, x = min(1, q / a), y = min(1, a / q); p.m.uniforms.corte.value.set(x, y, (1 - x) / 2, (1 - y) / 2); p.nivel = max(0, Math.log2(w * x / 16));
  }

  /** Índice de la obra bajo el puntero (coordenadas normalizadas -1..1) o -1. */
  tocada(x, y) { const q = this.rayo ||= new THREE.Raycaster(); this.escena.updateMatrixWorld(); q.setFromCamera(new THREE.Vector2(x, y), this.camara); const o = q.intersectObjects(this.paneles.map(p => p.o), false)[0]; return o ? o.object.userData.obra : -1; }

  /** Rectángulo en píxeles CSS que ocupa la imagen de la obra k, o null si queda detrás. Sirve para fundir con un video HTML. */
  caja(k) {
    const v = new THREE.Vector3(); let a = 1e9, b = 1e9, c = -1e9, d = -1e9; this.escena.updateMatrixWorld();
    for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { v.set(x * AI / 2, y * AH / 2, 0); this.paneles[k].o.localToWorld(v); v.applyMatrix4(this.camara.matrixWorldInverse); if (v.z > -.1) return null; v.applyMatrix4(this.camara.projectionMatrix); const X = (v.x + 1) / 2 * this.w, Y = (1 - v.y) / 2 * this.h; a = min(a, X); b = min(b, Y); c = max(c, X); d = max(d, Y); }
    return { x: a, y: b, ancho: c - a, alto: d - b };
  }

  tamano(w, h, dpr = 1) {
    this.w = w; this.h = h; this.r.setPixelRatio(dpr); this.r.setSize(w, h, false); const b = this.r.getDrawingBufferSize(new THREE.Vector2()), e = min(1, (this.calidad === 'alta' ? 960 : 640) / max(b.x, b.y)), x = max(2, round(b.x * e)), y = max(2, round(b.y * e));
    this.espejo.setSize(x, y); const u = this.piso.material.uniforms; u.lienzo.value.copy(b); u.medida.value.set(x, y); this.#mover();
  }

  #mover() {
    const { giro, activo, acercar, dx, dy } = this.vista, c = this.camara, a = this.w / this.h || 16 / 9;
    // de frente, la obra ocupa 52 % del ancho en 16:9 y casi todo en vertical
    let th = a >= 16 / 9 ? min(TV * a, 1.3) : mezcla(.56, TV * 16 / 9, min(1, max(0, (a - .46) / (16 / 9 - .46)))), tv = th / a;
    for (let k = 0; k < 6; k++) {
      let l = abs(giro - k) % 6; l = min(l, 6 - l); const s = 1 - paso(.12, .88, l), d = mezcla(DR, D, s), e = mezcla(ER, 1, s), { g } = this.paneles[k];
      g.position.set(sin(k * SEXTO) * d, Y0 + HP / 2, -cos(k * SEXTO) * d); g.scale.set(e, e, 1); this.uPanel.value[k].set(k * SEXTO, s, W * e / 2, HP * e / 2); this.uLejos.value[k] = d - .02;
    }
    const z = paso(0, 1, min(1, max(0, acercar))), k = activo >= 0 ? activo : round(giro), t = giro * SEXTO, q = max(W / 2 / th, HP / 2 / tv) * 1.03, ax = k * SEXTO, f = (D - q) * z, y = mezcla(OJO, Y0 + HP / 2, z);
    let dif = ((k - giro) % 6 + 9) % 6 - 3; const yaw = t + dif * SEXTO * z, px = dx * .14 * (1 - z), py = dy * .05 * (1 - z);
    c.position.set(sin(ax) * f + cos(yaw) * px, y + py, -cos(ax) * f + sin(yaw) * px); c.rotation.set(-py / D, -yaw + px / D, 0);
    c.aspect = a; c.fov = 2 * Math.atan(tv) * 180 / PI; c.updateProjectionMatrix(); if (this.subir) { c.projectionMatrix.elements[9] -= 2 * this.subir * (1 - z); c.projectionMatrixInverse.copy(c.projectionMatrix).invert(); } c.updateMatrixWorld();
    this.uOjo.value.copy(c.position); this.uOjoL.value.copy(c.position); this.piso.material.uniforms.foco.value = 1 / (2 * tv);
  }

  #pase(m, rt) { this.lamina.material = m; this.r.setRenderTarget(rt); this.r.render(this.plana, this.camPlana); }

  dibujar() {
    const { r } = this, antes = r.getRenderTarget(), auto = r.autoClear; r.autoClear = false;
    // 1. color medio de cada pantalla y su resplandor sobre piso, muro y techo
    for (let k = 0; k < 6; k++) { const p = this.paneles[k]; this.#recortar(p); const u = this.mColores.uniforms; u.imagen.value = p.m.uniforms.imagen.value; u.corte.value = p.m.uniforms.corte.value; u.hay.value = p.m.uniforms.hay.value; u.nivel.value = p.nivel || 0; this.colores.viewport.set(k * 4, 0, 4, 2); this.#pase(this.mColores, this.colores); }
    for (let i = 0; i < 3; i++) { this.mBrillo.uniforms.modo.value = i; this.#pase(this.mBrillo, this.brillo[i]); }
    // 2. la sala volteada: lo que el piso refleja
    this.salida.value = 0; this.piso.visible = false; this.cuarto.scale.y = -1; this.uOjoL.value.y *= -1; r.setRenderTarget(this.espejo); r.clear(true, true, false); r.render(this.escena, this.camara);
    // 3. la sala
    this.salida.value = 1; this.piso.visible = true; this.cuarto.scale.y = 1; this.uOjoL.value.y *= -1; r.setRenderTarget(antes); r.clear(true, true, false); r.render(this.escena, this.camara); r.autoClear = auto;
  }

  liberar() { this.escena.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); for (const k in this.t) this.t[k].value.dispose(); for (const x of [this.espejo, this.colores, ...this.brillo]) x.dispose(); this.mColores.dispose(); this.mBrillo.dispose(); }
}
