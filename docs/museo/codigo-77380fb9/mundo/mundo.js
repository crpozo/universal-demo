// El mundo del showroom: isla, pabellón, cielo, plantas, pantallas y reflejos. No sabe nada de la interfaz.
// La geometría, la luz y las posiciones salen de cinematics/showroom/isla.py; aquí no hay medidas propias.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';

const { PI, sin, cos, min, max, abs, hypot } = Math, TAU = PI * 2;
export const suave = (a, b, x) => { x = min(1, max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export const mezcla = (a, b, t) => a + (b - a) * t;
const ESC = 3.2;                                                       // la misma escala de cinematics/showroom/luz.py
const aqui = f => new URL('./' + f, import.meta.url).href;
export const cargador = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const texturas = new THREE.TextureLoader();

// Las superficies fijas toman su luz de los mapas: día y noche se mezclan con uNoche.
function hornea(m, dia, comun) {
  m.lightMap = dia; m.onBeforeCompile = s => {
    Object.assign(s.uniforms, comun);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uLuzNoche; uniform float uNoche;')
      .replace('#include <lights_fragment_maps>', `
        vec3 lDia = texture2D(lightMap, vLightMapUv).rgb, lNoche = texture2D(uLuzNoche, vLightMapUv).rgb, lz = mix(lDia * lDia, lNoche * lNoche, uNoche) * ${ESC.toFixed(1)};
        irradiance = lz * PI; float tapa = clamp(dot(lz, vec3(.34)) * 1.1, 0., 1.);
        #if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
          radiance += getIBLRadiance(geometryViewDir, geometryNormal, material.roughness) * tapa;
        #endif`)
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse = vec3(0.); reflectedLight.directSpecular = vec3(0.);');
  };
  m.customProgramCacheKey = () => 'hornea'; return m;
}
// Lo que se mueve toma la luz del punto donde está: sonda.sol (0..1) y sonda.luz (color de la luz que lo rodea).
export function conSonda(m, sonda) {
  const previo = m.onBeforeCompile; m.onBeforeCompile = (s, r) => {
    previo?.call(m, s, r); s.uniforms.uSol = sonda.sol; s.uniforms.uLuz = sonda.luz;
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uSol; uniform vec3 uLuz;')
      .replace('#include <lights_fragment_maps>', '#include <lights_fragment_maps>\nirradiance = uLuz * PI * (.80 + .26 * dot(geometryNormal, normalize((viewMatrix * vec4(.25, 1., .35, 0.)).xyz)));\n#if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)\nradiance *= clamp(dot(uLuz, vec3(.5)), .12, 1.);\n#endif')
      .replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse *= uSol; reflectedLight.directSpecular *= uSol;');
  };
  m.customProgramCacheKey = () => 'sonda' + (previo?.name || ''); return m;
}
// El GLB guarda posiciones comprimidas y las deshace con la matriz del nodo; aquí se pasan a metros para instanciarlas.
function suelta(o) { const g = o.geometry, p = g.attributes.position, n = p.count, a = new Float32Array(n * 3), v = new THREE.Vector3(); for (let i = 0; i < n; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); a[i * 3] = v.x; a[i * 3 + 1] = v.y; a[i * 3 + 2] = v.z; } g.setAttribute('position', new THREE.BufferAttribute(a, 3)); g.boundingBox = g.boundingSphere = null; o.position.set(0, 0, 0); o.quaternion.identity(); o.scale.setScalar(1); o.updateMatrixWorld(true); }
export const nuevaSonda = () => ({ sol: { value: 1 }, luz: { value: new THREE.Color(1, 1, 1) } });

const CIELO_V = `varying vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix * mat4(mat3(viewMatrix)) * vec4(position, 1.); gl_Position = p.xyww; }`;
const CIELO_F = `varying vec3 vD; uniform sampler2D dia, noche; uniform float uNoche;
void main(){ vec3 d = normalize(vD); vec2 uv = vec2(fract(atan(d.x, -d.z) / ${TAU.toFixed(6)}), .5 + asin(clamp(d.y, -1., 1.)) / ${PI.toFixed(6)});
  vec3 a = textureLod(dia, uv, 0.).rgb, b = textureLod(noche, uv, 0.).rgb; gl_FragColor = vec4(mix(a, b, uNoche), 1.);
  #include <colorspace_fragment>
}`;

const SUELO_V = `varying vec3 vP; varying vec4 vR; varying vec3 vN; uniform mat4 uEspejo; void main(){ vP = position; vN = normal; vR = uEspejo * vec4(position.x, 0., position.z, 1.); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`;
const SUELO_F = `
varying vec3 vP; varying vec4 vR; varying vec3 vN;
uniform sampler2D uLuzDia, uLuzNoche, uMascara, uConcreto, uDetalle, uReflejo; uniform float uNoche, uLado, uHora, uHay, uBrillo; uniform vec3 uOjo, uGuia, uCentro, uTono, uCielo; uniform vec2 uGiro, uElipse; uniform vec4 uAro;
float linea(float d, float a){ float w = fwidth(d) + 1e-5; return clamp((a - abs(d)) / w + .5, 0., 1.) * min(1., 2. * a / w); }
vec3 reflejo(vec2 uv, float ab, float az){ vec3 c = vec3(0.); float t = 0.; for (int i = 0; i < 9; i++) { float x = (float(i) + az) / 4.5 - 1., g = exp(-x * x * 2.2); c += g * textureLod(uReflejo, uv + vec2((fract(float(i) * .618 + az) - .5) * ab * .55, x * ab * 1.5), log2(1. + ab * 150.)).rgb; t += g; } return c / t; }
void main(){
  vec2 p = vP.xz, m = p / uLado * vec2(.5, -.5) + .5; vec2 tx = .6 / vec2(textureSize(uMascara, 0)); vec3 k = .25 * (texture2D(uMascara, m + tx).rgb + texture2D(uMascara, m - tx).rgb + texture2D(uMascara, m + vec2(tx.x, -tx.y)).rgb + texture2D(uMascara, m + vec2(-tx.x, tx.y)).rgb); float d = (k.r - .5) * 4., a = (k.g - .5) * 4.;
  vec3 l1 = texture2D(uLuzDia, m).rgb, l2 = texture2D(uLuzNoche, m).rgb, luz = mix(l1 * l1, l2 * l2, uNoche) * ${ESC.toFixed(1)};
  vec3 v = uOjo - vP; float lejos = length(v); v /= lejos; vec3 con = texture2D(uConcreto, p / 14.4 + .5).rgb, fino = texture2D(uDetalle, p / 1.9).rgb, medio = texture2D(uDetalle, p / 7.3).rgb;
  float pis = clamp(-d / (fwidth(d) + 1e-4) + .5, 0., 1.), ag = clamp(-a / (fwidth(a) + 1e-4) + .5, 0., 1.);
  // piedra pulida en losas de 1,2 x 2,4 m
  vec2 q = p / vec2(2.4, 1.2); q.x += .5 * mod(floor(q.y), 2.); vec2 id = floor(q), f = (fract(q) - .5) * vec2(2.4, 1.2); float junta = max(linea(abs(f.x) - 1.2, .0035), linea(abs(f.y) - .6, .0035)), az = fract(sin(dot(id, vec2(12.99, 78.23))) * 4375.85);
  vec3 piedra = vec3(.655, .635, .605) * (.93 + .10 * az + (con.r - .5) * .22 + (fino.g - .5) * .07); piedra *= 1. - .42 * junta;
  float borde = linea(d + .16, .11); piedra = mix(piedra, vec3(.80, .785, .76), borde); piedra *= 1. - .5 * linea(d + .30, .006);
  vec2 e = p - uCentro.xy; float ruta = (length(e / uElipse) - 1.) * min(uElipse.x, uElipse.y), dentro = step(-e.y / uElipse.y, 2.) * smoothstep(.62, .50, e.y / length(e));   // línea que une las estaciones
  float guia = max(linea(ruta, .022) * dentro, linea(p.x, .022) * smoothstep(uCentro.y + uElipse.y * .55, uCentro.y + uElipse.y * .55 + .1, p.y) * step(p.y, 27.)); piedra = mix(piedra, vec3(.10, .42, .38), guia);
  // césped
  float br = texture2D(uDetalle, p * vec2(3.1, 2.3)).r, br2 = texture2D(uDetalle, p * vec2(.83, 1.1) + .3).b; vec3 pasto = mix(vec3(.105, .185, .040), vec3(.235, .335, .085), clamp(.5 + (medio.r - .5) * 1.5 + (br2 - .5) * .9, 0., 1.)) * (.72 + .70 * br); pasto = mix(pasto, vec3(.30, .33, .12), clamp((con.b - .62) * 1.6, 0., .5));
  vec3 base = mix(pasto, piedra, pis);
  // luz de la patineta y su sombra
  vec2 g = p - uGuia.xy; vec2 gl = vec2(dot(g, uGiro), dot(g, vec2(-uGiro.y, uGiro.x))); float so = exp(-dot(gl * vec2(1.15, 2.3), gl * vec2(1.15, 2.3)) * 1.35) * uGuia.z; luz *= 1. - .62 * so; vec3 fulgor = vec3(.10, .86, .74) * exp(-dot(gl * vec2(.9, 1.5), gl * vec2(.9, 1.5)) * .95) * uGuia.z * mix(.42, .75, uNoche);
  vec2 ea = p - uAro.xy; luz += vec3(.12, .85, .75) * exp(-dot(ea, ea) / 3.2) * mix(.12, .5, uNoche) * uAro.z;
  vec3 col = base * (luz + fulgor) * uTono + vec3(.05, .62, .54) * guia * mix(.10, .75, uNoche);
  // reflejo: piedra pulida desigual, y agua con ondas
  float ruidoA = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(.06711056, .00583715)))); vec2 uv = vR.xy / vR.w; float ca = max(v.y, .02);
  if (pis > .01 || ag > .01) {
    float liso = clamp(.55 + (con.g - .5) * 1.1, 0., 1.), ab = mix(.030, .012, liso) * (1. - .55 * exp(-lejos / 9.)); vec2 des = (vec2(fino.r, medio.b) - .5) * .006; float fr = .045 + .60 * pow(1. - ca, 4.6);
    vec3 r = uHay > .5 ? reflejo(uv + des, ab, ruidoA) : uCielo * clamp(dot(luz, vec3(.4)), .15, 1.); float pe = pis * (1. - ag) * fr * mix(.70, 1.15, liso) * (1. - .7 * junta); col = mix(col, r, clamp(pe * uBrillo, 0., 1.));
    if (ag > .01) { float t = uHora; vec2 o = vec2(sin(p.x * 3.1 + t * .9) + sin(p.y * 4.3 - t * 1.1 + p.x) + 2. * (texture2D(uDetalle, p * .35 + t * .006).r - .5), cos(p.y * 3.7 + t * .8) + sin(p.x * 5.1 + t * 1.3) + 2. * (texture2D(uDetalle, p * .31 - t * .007).g - .5)) * .0035; vec3 rw = uHay > .5 ? textureLod(uReflejo, uv + o, 1.2).rgb : uCielo; float fw = .06 + .86 * pow(1. - ca, 3.2); vec3 fondo = vec3(.030, .125, .135) * (luz * 1.1 + .06) + vec3(.02, .20, .18) * uNoche * .35; vec3 w = mix(fondo, rw, fw); col = mix(col, w, ag); }
  }
  gl_FragColor = vec4(col, 1.);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export class Mundo {
  /** renderer con antialias. calidad: 'alta' | 'media' (sin reflejos ni pasto). */
  constructor(renderer, { calidad = 'alta' } = {}) {
    this.r = renderer; this.calidad = calidad; this.escena = new THREE.Scene(); this.camara = new THREE.PerspectiveCamera(52, 16 / 9, .12, 900); this.hora = 0; this.noche = 0; this.pantallas = [];
    this.u = { uNoche: { value: 0 }, uHora: { value: 0 }, uLuzNoche: { value: null }, uLuzNocheS: { value: null } };
    const gris = new THREE.DataTexture(new Uint8Array([120, 120, 120, 255]), 1, 1); gris.needsUpdate = true; this.gris = gris;
    this.sol = new THREE.DirectionalLight(0xffe6c4, 3.6); this.cieloLuz = new THREE.HemisphereLight(0xd6e6ff, 0x6d7550, 1.7); this.escena.add(this.sol, this.sol.target, this.cieloLuz);
    this.espejo = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, samples: 0 }); this.camEspejo = new THREE.PerspectiveCamera(); this.solo = []; // solo: lo que no aparece en el reflejo
  }

  async #tex(f, op = {}) {
    const t = await texturas.loadAsync(aqui(f)); t.colorSpace = op.color ? THREE.SRGBColorSpace : THREE.NoColorSpace; if (op.rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = op.an ? min(op.an, this.r.capabilities.getMaxAnisotropy()) : 1; if (op.plano) { t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; } t.flipY = op.vuelta !== false; if (op.canal) t.channel = op.canal; return t;
  }
  /** Lo que necesita la portada: cielo y especies de plantas. */
  async cargar(avance = () => {}) {
    let n = 0; const T = 12, ya = x => { avance(++n / T); return x; };
    const [datos, gltf, mascara, lS, lC, cielo, list, listN, roble, con, det, fondo] = await Promise.all([
      fetch(aqui('mundo.json')).then(r => { if (!r.ok) throw Error('mundo.json ' + r.status); return r.json(); }).then(ya), cargador.loadAsync(aqui('isla.glb')).then(ya), this.#tex('isla-mascara.webp', { plano: 1 }).then(ya),
      this.#tex('luz-dia-suelo.webp', { an: 8 }).then(ya), this.#tex('luz-dia-casa.webp', { canal: 1, plano: 1, vuelta: false }).then(ya), this.#tex('cielo-dia.webp', { color: 1, plano: 1 }).then(ya),
      this.#tex('listones.webp', { color: 1, rep: 1, an: 8 }).then(ya), this.#tex('listones-n.webp', { rep: 1, an: 8 }).then(ya), this.#tex('roble.webp', { color: 1, rep: 1, an: 4 }).then(ya), this.#tex('concreto.webp', { rep: 1, an: 4 }).then(ya), this.#tex('detalle.webp', { rep: 1, an: 8 }).then(ya), this.#tex('cielo-portada.webp', { color: 1, plano: 1 }).then(ya)]);
    this.d = datos; this.t = { mascara, lS, lC, cielo, list, listN, roble, con, det, fondo }; this.u.uLuzNoche.value = lC; this.u.uLuzNocheS.value = lS; this.nodo = {}; gltf.scene.updateMatrixWorld(true); gltf.scene.traverse(o => { if (!o.isMesh && !o.isGroup) return; this.nodo[o.name] ||= o; if (o.isMesh && o.name !== 'casa' && o.parent.name !== 'casa') suelta(o); });
    this.#leeLuz('dia', lS.image); this.#leeMascara(); this.#cielo(); this.#entorno(); this.#casa(); this.#suelo(); this.#plantas(); this.#lejos(); this.#rotulos(); this.poneNoche(0); return this;
  }
  /** Mapas de la noche: se piden cuando hacen falta. */
  cargarNoche() {
    return this.pidiendo ||= Promise.all([this.#tex('luz-noche-suelo.webp', { an: 8 }), this.#tex('luz-noche-casa.webp', { canal: 1, plano: 1, vuelta: false }), this.#tex('cielo-noche.webp', { color: 1, plano: 1 })]).then(([s, c, z]) => {
      this.u.uLuzNocheS.value = s; this.u.uLuzNoche.value = c; this.mCielo.uniforms.noche.value = z; this.#leeLuz('noche', s.image); this.entNoche = this.#pmrem(z); this.tieneNoche = true;
    }).catch(e => { this.pidiendo = null; throw e; });
  }

  // ---- luz por punto, para lo que se mueve
  #leeLuz(k, im) { const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, n, n); (this.sondas ||= {})[k] = g.getImageData(0, 0, n, n).data; }
  #leeMascara() { const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(this.t.mascara.image, 0, 0, n, n); this.mapa = g.getImageData(0, 0, n, n).data; }
  #en(M, x, z, salida) { const L = this.d.lado, n = 256, u = min(n - 1.001, max(0, (x / L + 1) / 2 * n - .5)), v = min(n - 1.001, max(0, (z / L + 1) / 2 * n - .5)), i = u | 0, j = v | 0, a = u - i, b = v - j; for (let c = 0; c < 3; c++) { const g = (p, q) => M[(q * n + p) * 4 + c]; salida[c] = ((g(i, j) * (1 - a) + g(i + 1, j) * a) * (1 - b) + (g(i, j + 1) * (1 - a) + g(i + 1, j + 1) * a) * b) / 255; } return salida; }
  /** Metros hasta el borde del pavimento: negativo sobre la piedra. */
  aPasto(x, z) { return (this.#en(this.mapa, x, z, this.tmpA ||= [0, 0, 0])[0] - .5) * 4; }
  altura(x, z) { return this.#en(this.mapa, x, z, this.tmpA ||= [0, 0, 0])[2] - .3; }
  sondea(x, z, sonda, f = 1) {
    const a = this.#en(this.sondas.dia, x, z, this.tmpB ||= [0, 0, 0]), b = this.#en(this.sondas.noche || this.sondas.dia, x, z, this.tmpC ||= [0, 0, 0]), n = this.noche, L = [0, 1, 2].map(i => mezcla(a[i] * a[i], b[i] * b[i], n) * ESC), lu = (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) / 3 * ESC, sol = suave(.75, 1.35, lu) * (1 - n) + n * .25;
    const t = .86 / max(.86, L[0] * .3 + L[1] * .55 + L[2] * .15); for (let i = 0; i < 3; i++) L[i] *= t; const s = sonda.sol, c = sonda.luz.value, q = min(1, f), am = mezcla(1, .52, sol * (1 - n)); s.value += (sol - s.value) * q; c.r += (max(.05, L[0] * am) - c.r) * q; c.g += (max(.055, L[1] * am) - c.g) * q; c.b += (max(.075, L[2] * am) - c.b) * q;
  }

  // ---- cielo y ambiente
  #cielo() {
    this.mCielo = new THREE.ShaderMaterial({ vertexShader: CIELO_V, fragmentShader: CIELO_F, uniforms: { dia: { value: this.t.cielo }, noche: { value: this.t.cielo }, uNoche: this.u.uNoche }, side: THREE.BackSide, depthWrite: false, toneMapped: false });
    this.boveda = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), this.mCielo); this.boveda.frustumCulled = false; this.boveda.renderOrder = -10; this.escena.add(this.boveda);
  }
  #pmrem(tex) { const g = new THREE.PMREMGenerator(this.r), e = new THREE.Scene(), m = this.mCielo.clone(); m.uniforms.dia.value = m.uniforms.noche.value = tex; m.uniforms.uNoche = { value: 0 }; const b = new THREE.Mesh(this.boveda.geometry, m); b.frustumCulled = false; e.add(b); const t = g.fromScene(e, 0, .1, 10).texture; g.dispose(); return t; }
  #entorno() { this.entDia = this.#pmrem(this.t.cielo); this.escena.environment = this.entDia; }
  poneNoche(n) {
    this.noche = n; this.u.uNoche.value = n; const dia = 1 - n, s = this.d.sol, v = n < .5 ? s.dia : s.noche; this.sol.position.set(v[0] * 60, v[1] * 60, v[2] * 60); this.sol.intensity = n < .5 ? 3.5 * (1 - n * 2) + .001 : 1.0 * (n * 2 - 1); this.sol.color.set(n < .5 ? 0xffe4c0 : 0x9db8ff);
    this.cieloLuz.intensity = mezcla(1.75, .78, n); this.calor?.value.setRGB(1, .80, .60).multiplyScalar(mezcla(.10, .62, n)); this.cieloLuz.color.set(0xd6e6ff).lerp(new THREE.Color(0x6f8fd8), n); this.cieloLuz.groundColor.set(0x757c58).lerp(new THREE.Color(0x4a3a2e), n);
    this.escena.environment = n > .5 && this.entNoche ? this.entNoche : this.entDia; this.escena.environmentIntensity = mezcla(.85, 1.1, n); if (this.mPuff) this.mPuff.color.set(0xffffff).lerp(new THREE.Color(0x51648f), n); if (this.mRoca) this.mRoca.color.setScalar(mezcla(1, .7, n));
    if (this.led) { this.led.color.setRGB(1, .84, .62).multiplyScalar(mezcla(1.15, 1.7, n)); this.ledt.color.setRGB(.20, .92, .80).multiplyScalar(mezcla(.8, 1.5, n)); }
    for (const p of this.pantallas) p.m.color.setScalar(mezcla(.95, 1.02, n));
  }

  // ---- pabellón
  #casa() {
    const { t } = this, com = { uLuzNoche: this.u.uLuzNoche, uNoche: this.u.uNoche }, est = (o, h = true) => { const m = new THREE.MeshStandardMaterial(o); return h ? hornea(m, t.lC, com) : m; };
    for (const k of ['list', 'listN']) t[k].repeat.set(1 / 1.2, 1 / 1.2); t.roble.repeat.set(1 / 1.3, 1 / 1.3);
    this.led = new THREE.MeshBasicMaterial({ color: 0xffd8a0, toneMapped: false }); this.ledt = new THREE.MeshBasicMaterial({ color: 0x35e6cc, toneMapped: false });
    const M = { yeso: est({ color: 0xe9e5df, roughness: .8 }), blanco: est({ color: 0xefeeec, roughness: .42 }), listones: est({ map: t.list, normalMap: t.listN, normalScale: new THREE.Vector2(.7, .7), roughness: .62, side: THREE.DoubleSide }), roble: est({ map: t.roble, roughness: .5 }), metal: est({ color: 0x23262c, roughness: .42, metalness: .35 }), tierra: est({ color: 0x3a2a1e, roughness: 1 }), led: this.led, ledt: this.ledt };
    M.yeso.side = M.blanco.side = M.roble.side = M.metal.side = THREE.DoubleSide;
    const c = this.nodo.casa; c.traverse(o => { if (o.isMesh) { o.material = M[o.material.name] || M.blanco; o.frustumCulled = false; } }); this.casa = c; this.escena.add(c);
    // pantallas
    const [w, h, y] = this.d.pantalla, hoja = new THREE.PlaneGeometry(w, h);
    this.d.estaciones.forEach((e, k) => { const m = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false }), o = new THREE.Mesh(hoja, m); m.map = this.gris; o.position.set(e.pantalla[0] + e.n[0] * .005, y + h / 2, e.pantalla[1] + e.n[1] * .005); o.rotation.y = Math.atan2(e.n[0], e.n[1]); o.userData.estacion = k; this.escena.add(o); this.pantallas.push({ o, m }); });
    this.escena.updateMatrixWorld(true);
  }
  /** Cuelga una textura (imagen o video) en la pantalla k. */
  pantalla(k, tex) { const p = this.pantallas[k]; tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4; if (!tex.isVideoTexture) { tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter; } p.m.map = tex; p.m.needsUpdate = true; }
  /** Rectángulo en píxeles CSS que ocupa la pantalla k, para fundir con la ficha. */
  caja(k) {
    const [w, h] = this.d.pantalla, v = new THREE.Vector3(); let a = 1e9, b = 1e9, c = -1e9, d = -1e9;
    for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { v.set(x * w / 2, y * h / 2, 0); this.pantallas[k].o.localToWorld(v); v.project(this.camara); if (v.z > 1) return null; const X = (v.x + 1) / 2 * this.w, Y = (1 - v.y) / 2 * this.h; a = min(a, X); b = min(b, Y); c = max(c, X); d = max(d, Y); }
    return { x: a, y: b, ancho: c - a, alto: d - b };
  }
  // número y nombre de cada estación, pintados en el muro sobre su pieza
  #rotulos() { this.rotulos = this.d.estaciones.map(e => { const o = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 1.25), new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, toneMapped: false })); o.position.set(e.rotulo[0] + e.rn[0] * .06, 3.60, e.rotulo[1] + e.rn[1] * .06); o.rotation.y = Math.atan2(e.rn[0], e.rn[1]); o.visible = false; this.escena.add(o); return o; }); }
  rotula(textos) {
    textos.forEach((s, k) => { const c = document.createElement('canvas'); c.width = 1024; c.height = 512; const g = c.getContext('2d'); g.fillStyle = '#fffaf2'; g.textAlign = 'center'; g.font = '600 300px Outfit, sans-serif'; g.fillText(String(k + 1).padStart(2, '0'), 512, 292); g.font = '500 92px Outfit, sans-serif'; g.fillText(s, 512, 432); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; this.rotulos[k].material.map = t; this.rotulos[k].material.needsUpdate = true; this.rotulos[k].visible = true; });
  }

  // ---- suelo
  #suelo() {
    const { t, d } = this, est = d.estaciones[2], c = d.centro, ry = d.muro.b - 5.9, rx = d.muro.a - 5.9;
    this.mSuelo = new THREE.ShaderMaterial({ vertexShader: SUELO_V, fragmentShader: SUELO_F, uniforms: { uLuzDia: { value: t.lS }, uLuzNoche: this.u.uLuzNocheS, uMascara: { value: t.mascara }, uConcreto: { value: t.con }, uDetalle: { value: t.det }, uReflejo: { value: this.espejo.texture }, uNoche: this.u.uNoche, uHora: this.u.uHora, uLado: { value: d.lado }, uHay: { value: 0 }, uBrillo: { value: 1 }, uOjo: { value: this.camara.position }, uGuia: { value: new THREE.Vector3(0, 0, 0) }, uGiro: { value: new THREE.Vector2(1, 0) }, uCentro: { value: new THREE.Vector3(c[0], c[1], 0) }, uElipse: { value: new THREE.Vector2(rx, ry) }, uAro: { value: new THREE.Vector4(d.portico[0], d.portico[1], 1, 0) }, uTono: { value: new THREE.Color(1, 1, 1) }, uCielo: { value: new THREE.Color(.62, .74, .92) }, uEspejo: { value: new THREE.Matrix4() } } });
    this.piso = this.nodo.suelo; this.piso.material = this.mSuelo; this.piso.frustumCulled = false; this.escena.add(this.piso);
    const r = this.nodo.roca; this.mRoca = new THREE.MeshLambertMaterial({ vertexColors: true }); r.material = this.mRoca; this.escena.add(r); this.roca = r; this.solo.push(r);
  }

  // ---- plantas
  /** Malla instanciada de una especie con balanceo. lista: [x, y, z, giro, escala]. */
  mata(k, lista, tinte = () => 1) {
    const hace = calor => { const m = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide }); m.onBeforeCompile = s => { s.uniforms.uHora = this.u.uHora; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uHora;').replace('#include <begin_vertex>', `#include <begin_vertex>
      vec4 raiz = instanceMatrix * vec4(0., 0., 0., 1.); float alt = max(transformed.y, 0.), am = min(alt * alt * .05, .16) + alt * .012; transformed.x += am * (sin(uHora * 1.25 + raiz.x * .45 + raiz.z * .3) + .45 * sin(uHora * 2.9 + position.x * 3. + raiz.z)); transformed.z += am * .7 * sin(uHora * 1.05 + raiz.z * .5 + position.y);`);
      s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nif (!gl_FrontFacing) normal = -normal;');   // las hojas usan la normal de la copa por las dos caras
      if (calor) { s.uniforms.uCalor = calor; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uCalor;').replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * uCalor;'); } }; m.customProgramCacheKey = () => 'planta' + !!calor; return m; };
    this.calor ||= { value: new THREE.Color(0, 0, 0) }; this.mPlanta ||= hace(null); this.mCentral ||= hace(this.calor);   // el árbol del pabellón recibe además la luz de los aros
    const g = this.nodo['v_' + k].geometry, o = new THREE.InstancedMesh(g, k === 'central' ? this.mCentral : this.mPlanta, lista.length), M = new THREE.Matrix4(), q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), p = new THREE.Vector3(), s = new THREE.Vector3(), c = new THREE.Color();
    lista.forEach((e, i) => { M.compose(p.set(e[0], e[1], e[2]), q.setFromAxisAngle(Y, e[3]), s.setScalar(e[4])); o.setMatrixAt(i, M); o.setColorAt(i, c.setScalar(tinte(e))); }); o.computeBoundingSphere(); o.userData.especie = k; return o;
  }
  #plantas() {
    const alta = this.calidad === 'alta', chicas = { pasto: alta ? 1 : 0, lavanda: alta ? 1 : .6, rosa: alta ? 1 : .5, margarita: alta ? 1 : .45, arbusto: 1, boj: alta ? 1 : .8 }, tmp = [0, 0, 0]; this.jardin = new THREE.Group(); this.escena.add(this.jardin); this.menudas = [];
    const som = e => { const a = this.#en(this.sondas.dia, e[0], e[2], tmp); return .50 + .56 * suave(.25, 1.25, (a[0] * a[0] + a[1] * a[1] + a[2] * a[2]) / 3 * ESC); };
    for (const [k, L] of Object.entries(this.d.plantas)) {
      const f = chicas[k]; let l = f === undefined ? L : L.filter((_, i) => (i * .618) % 1 < f); if (!l.length) continue;
      const sec = f === undefined ? [l] : l.reduce((a, e) => { (a[(e[0] > 0 ? 1 : 0) + (e[2] > 17 ? 2 : e[2] > 6 ? 4 : 0)] ||= []).push(e); return a; }, []).filter(Boolean);   // por zonas, para no dibujar lo que queda atrás
      for (const z of sec) { const o = this.mata(k, z, k === 'central' ? () => .86 : som); this.jardin.add(o); if (f !== undefined) { this.menudas.push(o); this.solo.push(o); } }
    }
  }
  #lejos() {                                                           // islotes, nubes cercanas y pétalos
    this.islotes = [[-78, 2, -46, 1, 0], [92, 12, -70, 1.25, 1], [-120, 20, 40, 1.5, 0], [70, -9, 62, .9, 1], [-58, -12, 74, .8, 1], [128, 26, 18, 1.7, 0], [10, 16, -140, 1.6, 0]].map(([x, y, z, e, k], i) => { const g = new THREE.Group(), r = new THREE.Mesh(this.nodo['islote' + k].geometry, this.mRoca), q = k ? 1.6 : 2.4; g.add(r, this.mata('cerezo', [[-q * .3, -.1, 0, i, 1]]), this.mata('cipres', [[q, -.1, -.6, 0, .9], [q * .5, -.1, q * .8, 0, .65], [-q * .3, -.1, -q, 0, 1.1]])); g.position.set(x, y, z); g.scale.setScalar(e); g.rotation.y = i * 1.7; g.userData = { y, f: i * 1.3 }; this.escena.add(g); return g; });
    const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d'); let s = 5; const az = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < 90; i++) { const a = az() * TAU, r = 74 * Math.sqrt(az()), x = 128 + cos(a) * r * 1.15, y = 140 + sin(a) * r * .62, q = 22 + 34 * az(), d = g.createRadialGradient(x, y - q * .2, 0, x, y, q), l = 226 + 29 * (1 - (y - 80) / 120); d.addColorStop(0, `rgba(${l},${l + 2},255,.16)`); d.addColorStop(1, 'rgba(235,242,255,0)'); g.fillStyle = d; g.fillRect(x - q, y - q, q * 2, q * 2); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; this.mPuff = new THREE.SpriteMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false, opacity: .9 }); this.nubes = new THREE.Group(); this.escena.add(this.nubes);
    for (let i = 0; i < 26; i++) { const p = new THREE.Sprite(this.mPuff), a = i / 26 * TAU + az() * .2, r = 44 + 26 * az(); p.position.set(cos(a) * r, -13 - 8 * az(), sin(a) * r); p.scale.set(34 + 22 * az(), 17 + 8 * az(), 1); p.userData = { a, r, y: p.position.y }; this.nubes.add(p); }
    const n = this.calidad === 'alta' ? 150 : 60, pg = new THREE.PlaneGeometry(.075, .05); this.petalos = new THREE.InstancedMesh(pg, new THREE.MeshLambertMaterial({ color: 0xffb3c8, side: THREE.DoubleSide, emissive: 0x4a2330 }), n); this.petalos.frustumCulled = false; this.petalos.userData.p = Array.from({ length: n }, () => [az(), az(), az(), az()]); this.escena.add(this.petalos); this.solo.push(this.nubes, this.petalos, ...this.islotes);
  }
  #mueve(dt) {
    this.hora += dt; this.u.uHora.value = this.hora; const h = this.hora; for (const g of this.islotes) { g.position.y = g.userData.y + sin(h * .35 + g.userData.f) * .9; } for (const p of this.nubes.children) { const u = p.userData, a = u.a + h * .004; p.position.set(cos(a) * u.r, u.y + sin(h * .2 + u.a * 3) * .5, sin(a) * u.r); }
    const c = this.camara.position, M = this.tM ||= new THREE.Matrix4(), q = this.tQ ||= new THREE.Quaternion(), e = this.tE ||= new THREE.Euler(), v = this.tV ||= new THREE.Vector3(), u = this.tU ||= new THREE.Vector3(1, 1, 1), L = 26, en = (x, o) => ((x - o + L / 2) % L + L) % L - L / 2 + o;
    this.petalos.userData.p.forEach(([a, b, d, f], i) => { const y = 5.6 - ((b * 6 + h * (.22 + .16 * f)) % 6); v.set(en(a * L + h * .32 + sin(h * .9 + i) * .4, c.x), y, en(d * L + h * .14 + cos(h * .7 + i) * .4, c.z)); const R = hypot(v.x - this.d.centro[0], (v.z - this.d.centro[1]) * 1.25); q.setFromEuler(e.set(h * (1 + f) + i, i, h * .8 + d * 6)); M.compose(v, q, u.setScalar(R < 19 && R > 6 ? 0 : 1)); this.petalos.setMatrixAt(i, M); }); this.petalos.instanceMatrix.needsUpdate = true;
  }

  // ---- dibujo
  tamano(w, h, dpr) { this.w = w; this.h = h; this.r.setPixelRatio(dpr); this.r.setSize(w, h, false); this.camara.aspect = w / h; this.camara.updateProjectionMatrix(); const b = this.r.getDrawingBufferSize(new THREE.Vector2()), k = min(.5, 760 / max(b.x, b.y)); this.espejo.setSize(max(4, Math.round(b.x * k)), max(4, Math.round(b.y * k))); }
  /** La posición de la guía ilumina y sombrea el piso. fuerza 0..1. */
  guia(x, z, giro, fuerza) { const u = this.mSuelo.uniforms; u.uGuia.value.set(x, z, fuerza); u.uGiro.value.set(sin(giro), cos(giro)); }
  avanzar(dt) { this.#mueve(dt); }
  #refleja() {
    const u = this.mSuelo.uniforms, si = this.calidad === 'alta' && !this.sinReflejo; u.uHay.value = si ? 1 : 0; u.uCielo.value.setRGB(mezcla(.60, .05, this.noche), mezcla(.72, .08, this.noche), mezcla(.90, .17, this.noche)); if (!si) return;
    const c = this.camara, v = this.camEspejo, p = c.position, n = this.tN ||= new THREE.Vector3(); c.updateMatrixWorld(); c.getWorldDirection(n); v.position.set(p.x, -p.y, p.z); v.up.set(0, 1, 0).applyQuaternion(c.quaternion); v.up.y *= -1; v.up.negate(); v.lookAt(p.x + n.x, -p.y - n.y, p.z + n.z); v.projectionMatrix.copy(c.projectionMatrix); v.projectionMatrixInverse.copy(c.projectionMatrixInverse); v.near = c.near; v.far = c.far; v.updateMatrixWorld();
    u.uEspejo.value.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(v.projectionMatrix).multiply(v.matrixWorldInverse);
    const vis = this.solo.map(o => o.visible); this.solo.forEach(o => o.visible = false); this.piso.visible = false; const r = this.r, ant = r.getRenderTarget(), som = u.uOjo.value; r.setRenderTarget(this.espejo); r.clear(); r.render(this.escena, v); r.setRenderTarget(ant); this.solo.forEach((o, i) => o.visible = vis[i]); this.piso.visible = true;
  }
  dibujar(destino = null) { this.#refleja(); this.r.setRenderTarget(destino); this.r.clear(); this.r.render(this.escena, this.camara); this.r.setRenderTarget(null); }
}
